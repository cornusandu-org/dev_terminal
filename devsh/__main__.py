import logging
import argparse
from .conf_logging import logger, DEV_LEVEL, console, file, file_logger
import threading
from collections import deque
import time
import os

command_que = deque()
command_que_loc = threading.RLock()

stdout_que = deque()
stdout_que_loc = threading.RLock()

ready = True
ready_l = threading.RLock()

def command_executer():
    global ready, ready_l, command_que, stdout_que, command_que_loc, stdout_que_loc
    with ready_l:
        ready = False
    logger.info("execute service started")
    while True:
        with command_que_loc:
            try:
                with ready_l:
                    ready = False
                
                cmd = command_que.popleft()
                file_logger.dev(f"Executing: {cmd}")
                
                try:
                    PATH = os.environ['PATH']
                except BaseException as e:
                    logger.exception("An error occured", e)

                with stdout_que_loc:
                    stdout_que.append("Executed")

            except IndexError:
                with ready_l:
                    ready = True
                time.sleep(0.3)
                pass
        time.sleep(0.01)

def output_service():
    global ready, ready_l, command_que, stdout_que, command_que_loc, stdout_que_loc
    logger.info("output service started")
    while True:
        with stdout_que_loc:
            try:
                with ready_l:
                    ready = False

                output = stdout_que.popleft()
                print(output)
                file_logger.dev(f"Output: {output}")
                with ready_l:
                    ready = True
            except IndexError:
                with ready_l:
                    ready = True
                time.sleep(0.3)
                pass
        time.sleep(0.01)

def main():
    global ready, ready_l, command_que, stdout_que, command_que_loc, stdout_que_loc
    threading.Thread(target=command_executer, daemon=True, name="execute service").start()
    threading.Thread(target=output_service, daemon=True, name="output service").start()

    while True:
        cmd = input("> ")
        with command_que_loc:
            command_que.append(cmd)
        
        while len(stdout_que) > 0 or len(command_que) > 0:
            time.sleep(0.01)

        while not ready:
            time.sleep(0.01)
        
        time.sleep(0.1)

if __name__ == "__main__":
    logger.info("App started.")
    parser = argparse.ArgumentParser(description="Run the application")
    parser.add_argument("--dev", action="store_true", help="Enable debug mode")
    parser.add_argument("--prod", action="store_true", help="Reduce logging")
    args = parser.parse_args()

    if args.dev:
        logger.setLevel(DEV_LEVEL)
        console.setLevel(DEV_LEVEL)
        file.setLevel(DEV_LEVEL)
        logger.dev("Development mode enabled")
    if args.prod:
        logger.setLevel(logging.WARNING)
        console.setLevel(logging.WARNING)
        file.setLevel(DEV_LEVEL)
        logger.info("Production mode enabled")

    main()
    logger.warning("Exit point reached.")
    exit(0)
