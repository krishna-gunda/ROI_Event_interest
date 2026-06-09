import pika
import cv2
import numpy as np
import threading
import sys

# ── Config ──────────────────────────────────────────────────────────────────
RMQ_HOST     = 'localhost'
RMQ_PORT     = 5672
RMQ_USERNAME = 'guest'
RMQ_PASSWORD = 'guest'
RMQ_EXCHANGE = 'camera_exchange'

QUEUES = [
    'camera_1_queue',
    'camera_2_queue',
    'camera_3_queue',
    'camera_4_queue',
]

FRAME_WIDTH  = 640
FRAME_HEIGHT = 360

# ── Shared dict — threads write frames, main thread reads and shows ─────────
latest_frames = {}          # { camera_id: frame }
frames_lock   = threading.Lock()


# ── Consumer thread — only decodes, never calls imshow ──────────────────────
def consume_queue(queue_name):
    camera_id = queue_name.replace('_queue', '')

    try:
        credentials = pika.PlainCredentials(RMQ_USERNAME, RMQ_PASSWORD)
        parameters  = pika.ConnectionParameters(host=RMQ_HOST, port=RMQ_PORT, credentials=credentials)
        connection  = pika.BlockingConnection(parameters)
        channel     = connection.channel()

        channel.exchange_declare(exchange=RMQ_EXCHANGE, exchange_type='direct', durable=True)
        channel.queue_declare(queue=queue_name, durable=True)
        channel.queue_bind(queue=queue_name, exchange=RMQ_EXCHANGE, routing_key=camera_id)

        print(f'[{camera_id}] Connected — waiting for frames ...')

        def callback(ch, method, properties, body):
            frame_array = np.frombuffer(body, dtype=np.uint8)
            frame       = cv2.imdecode(frame_array, cv2.IMREAD_COLOR)

            if frame is not None:
                frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))

                # Add label from RabbitMQ headers
                headers = properties.headers or {}
                usecase = headers.get('usecase', '')
                model   = headers.get('model', '')
                label   = f"{camera_id} | {usecase} | {model}"
                cv2.putText(frame, label, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

                # Save latest frame — main thread will display it
                with frames_lock:
                    latest_frames[camera_id] = frame

                print(f'[{camera_id}] Frame received and decoded')

            ch.basic_ack(delivery_tag=method.delivery_tag)

        channel.basic_consume(queue=queue_name, on_message_callback=callback)
        channel.start_consuming()

    except Exception:
        er_type, er_msg, er_line = sys.exc_info()
        print(f'[{camera_id}] Error | line {er_line.tb_lineno} | {er_type.__name__}: {er_msg}')


# ── Main ─────────────────────────────────────────────────────────────────────
if __name__ == '__main__':

    # Start one consumer thread per queue
    for queue in QUEUES:
        t = threading.Thread(target=consume_queue, args=(queue,), daemon=True)
        t.start()

    print('Press Q to quit.')

    # Main thread handles all OpenCV display
    while True:
        with frames_lock:
            frames_copy = dict(latest_frames)

        for camera_id, frame in frames_copy.items():
            cv2.imshow(camera_id, frame)

        key = cv2.waitKey(2) & 0xFF
        if key == ord('q'):
            break

    cv2.destroyAllWindows()
    print('Closed.')