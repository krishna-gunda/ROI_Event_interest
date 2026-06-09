import os
import sys
from multiprocessing import Pool


from thread_manager import ThreadManager

from logging_code import setup_logging
logger = setup_logging('ProcessManager')


# Must be top-level (not inside a class) so multiprocessing can pickle it
def process_worker(args):
    camera_group, camera_detail = args
    pid = os.getpid()

    try:
        logger.info(f"PID={pid} | START | group={camera_group}")

        tm      = ThreadManager(camera_group, camera_detail)
        results = tm.run()

        logger.info(f"PID={pid} | DONE | group={camera_group}")
        return {'pid': pid, 'group': camera_group, 'threads': results}

    except Exception:
        er_type, er_msg, er_line = sys.exc_info()
        logger.error(f"PID={pid} | line {er_line.tb_lineno} | {er_type.__name__}: {er_msg}")
        return {'pid': pid, 'group': camera_group, 'threads': [], 'error': str(er_msg)}


class ProcessManager:

    def __init__(self, camera_groups, camera_detail):
        self.camera_groups = camera_groups
        self.camera_detail = camera_detail

    def run(self):
        pool_args = [(group, self.camera_detail) for group in self.camera_groups]

        logger.info(f"Spawning {len(self.camera_groups)} process(es)")

        with Pool(processes=len(self.camera_groups)) as pool:
            all_results = pool.map(process_worker, pool_args)

        all_results.sort(key=lambda x: x['pid'])

        for proc in all_results:
            logger.info(f"  PID={proc['pid']} | group={proc['group']}")
            for t in proc.get('threads', []):
                icon = '[OK]' if t['status'] == 'success' else '[ERR]'
                logger.info(f"    {icon} camera='{t['camera_id']}' | status={t['status']}")

        return all_results