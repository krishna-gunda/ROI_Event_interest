import threading
import time
import sys
import os
import cv2

from rabbitmq_producer import publish_frame
from logging_code import setup_logging

logger = setup_logging('ThreadManager')

FRAME_INTERVAL = 5  # seconds between frames


def camera_thread(camera_id, cam_info, results):
    pid        = os.getpid()
    tid        = threading.get_ident()
    video_path = cam_info.get('video_path', '')

    try:
        logger.info(f"PID={pid} TID={tid} | START | camera='{camera_id}' | path='{video_path}'")

        cap = cv2.VideoCapture(video_path)

        if not cap.isOpened():
            raise RuntimeError(f"Cannot open video: {video_path}")

        frame_count = 0

        while True:
            ret, frame = cap.read()

            if not ret or frame is None:
                logger.info(f"PID={pid} TID={tid} | Video ended | camera='{camera_id}' | frames={frame_count}")
                break

            # Encode frame as JPEG
            success, buffer = cv2.imencode('.jpg', frame)
            if not success:
                logger.error(f"JPEG encode failed | camera='{camera_id}'")
                continue

            frame_bytes  = buffer.tobytes()
            frame_count += 1

            logger.info(f"PID={pid} TID={tid} | Frame {frame_count} captured | camera='{camera_id}' | size={len(frame_bytes)} bytes")

            # Publish to RabbitMQ — video_path, usecase, model etc all come from cam_info (Redis JSON)
            publish_frame(camera_id, frame_bytes, cam_info)

            time.sleep(FRAME_INTERVAL)

        cap.release()

        results.append({'camera_id': camera_id, 'status': 'success', 'frames': frame_count})
        logger.info(f"PID={pid} TID={tid} | DONE | camera='{camera_id}'")

    except Exception:
        er_type, er_msg, er_line = sys.exc_info()
        logger.error(f"PID={pid} TID={tid} | camera='{camera_id}' | line {er_line.tb_lineno} | {er_type.__name__}: {er_msg}")
        results.append({'camera_id': camera_id, 'status': 'error', 'error': str(er_msg)})


class ThreadManager:

    def __init__(self, camera_group, camera_detail):
        self.camera_group  = camera_group
        self.camera_detail = camera_detail

    def run(self):
        results = []
        threads = []

        for camera_id in self.camera_group:
            cam_info = self.camera_detail.get(camera_id, {})

            if not cam_info.get('video_path'):
                logger.warning(f"No video_path for '{camera_id}' — skipping")
                continue

            t = threading.Thread(
                target = camera_thread,
                args   = (camera_id, cam_info, results),
                name   = f'Thread-{camera_id}'
            )
            threads.append(t)

        for t in threads:
            logger.info(f"Launching {t.name}")
            t.start()

        for t in threads:
            t.join()

        return results