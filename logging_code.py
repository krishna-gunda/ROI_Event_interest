import logging
import sys
import os


def setup_logging(script_name):
    try:
        logger = logging.getLogger(script_name)

        if not logger.handlers:

            logger.setLevel(logging.DEBUG)

            # Current folder
            base_dir = os.path.dirname(os.path.abspath(__file__))

            # Logs folder
            log_dir = os.path.join(base_dir, 'logs')

            os.makedirs(log_dir, exist_ok=True)

            # Correct log path
            log_path = os.path.join(
                log_dir,
                f'{script_name}.log'
            )

            handler = logging.FileHandler(
                filename=log_path,
                mode='a',
                encoding='utf-8'
            )

            formatter = logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s'
            )

            handler.setFormatter(formatter)

            logger.addHandler(handler)

            logger.propagate = False

        return logger

    except Exception:
        er_type, er_msg, er_line = sys.exc_info()

        print(
            f'Error in lineno {er_line.tb_lineno} '
            f'due to {er_type.__name__} and Reason {er_msg}'
        )