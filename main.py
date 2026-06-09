import json
import os
import sys
import redis
import logger
import logging_code
import process_manager

from config import redis_connection
from logging_code import setup_logging
from process_manager import ProcessManager

logger = setup_logging('Main')

CAMERAS_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.json')
GROUP_SIZE     = 2   # cameras per process


class CameraSystem:

    def __init__(self):
        cfg      = redis_connection()
        self.r   = redis.Redis(host=cfg['redis_host'], port=cfg['redis_port'], decode_responses=True)
        self.key = cfg['redis_key']

        logger.info('Application started')
        self.start()


    # ── Step 1: Load JSON into Redis if key is missing ─────────────────
    def start(self):
        try:
            self.r.ping()
            logger.info('Redis connected')

            if not self.r.exists(self.key):
                logger.info('Key not found — loading from cameras.json')
                self.load_cameras()
            else:
                logger.info('Key found in Redis')

            self.run()

        except Exception:
            er_type, er_msg, er_line = sys.exc_info()
            logger.error(f'line {er_line.tb_lineno} | {er_type.__name__}: {er_msg}')


    # ── Step 2: Read cameras.json and store in Redis ────────────────────
    def load_cameras(self):
        try:
            with open(CAMERAS_JSON, 'r') as f:
                data = json.load(f)

            camera_details = data
            self.r.set(self.key, json.dumps(camera_details))
            logger.info(f'Loaded {len(camera_details)} cameras into Redis')

        except Exception:
            er_type, er_msg, er_line = sys.exc_info()
            logger.error(f'line {er_line.tb_lineno} | {er_type.__name__}: {er_msg}')


    # ── Step 3: Get cameras from Redis, group them, run processes ───────
    def run(self):
        try:
            raw = self.r.get(self.key)
            if not raw:
                logger.error('No camera data found in Redis')
                return

            camera_detail  = json.loads(raw)
            all_camera_ids = list(camera_detail.keys())

            logger.info(f'Total cameras: {len(all_camera_ids)}')

            # Group cameras — 2 per process
            camera_groups = [
                all_camera_ids[i : i + GROUP_SIZE]
                for i in range(0, len(all_camera_ids), GROUP_SIZE)
            ]

            logger.info(f'Groups: {camera_groups}')

            pm = ProcessManager(camera_groups, camera_detail)
            pm.run()

            logger.info('All processes complete — application shutdown')

        except Exception:
            er_type, er_msg, er_line = sys.exc_info()
            logger.error(f'line {er_line.tb_lineno} | {er_type.__name__}: {er_msg}')


if __name__ == '__main__':
    CameraSystem()