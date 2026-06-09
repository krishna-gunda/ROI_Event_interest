import pika
import time
import sys

from config import rabbitmq_connection

from logging_code import setup_logging
logger = setup_logging('RabbitMQ')


def publish_frame(camera_id, frame_bytes, cam_info):
    connection = None
    try:
        cfg = rabbitmq_connection()

        credentials = pika.PlainCredentials(cfg['username'], cfg['password'])
        parameters  = pika.ConnectionParameters(host=cfg['host'], port=cfg['port'], credentials=credentials)
        connection  = pika.BlockingConnection(parameters)
        channel     = connection.channel()

        exchange   = cfg['exchange']
        queue_name = f'{camera_id}_queue'

        channel.exchange_declare(exchange=exchange, exchange_type='direct', durable=True)
        channel.queue_declare(queue=queue_name, durable=True)
        channel.queue_bind(queue=queue_name, exchange=exchange, routing_key=camera_id)

        headers = {
            'camera_id' : cam_info.get('camera_id', camera_id),
            'camera_ip' : cam_info.get('camera_ip', ''),
            'rtsp'      : cam_info.get('rtsp', ''),
            'usecase'   : ','.join(cam_info.get('usecase', [])),
            'model'     : cam_info.get('model', ''),
            'timestamp' : str(time.time())
        }

        channel.basic_publish(
            exchange    = exchange,
            routing_key = camera_id,
            body        = frame_bytes,
            properties  = pika.BasicProperties(
                delivery_mode = 2,
                content_type  = 'image/jpeg',
                headers       = headers
            )
        )

        logger.info(f"Published frame | camera='{camera_id}' | queue='{queue_name}' | size={len(frame_bytes)} bytes")

    except Exception:
        er_type, er_msg, er_line = sys.exc_info()
        logger.error(f'line {er_line.tb_lineno} | {er_type.__name__}: {er_msg}')

    finally:
        if connection and not connection.is_closed:
            connection.close()