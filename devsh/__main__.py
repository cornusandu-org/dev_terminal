import logging
import argparse
from .conf_logging import logger, DEV_LEVEL, console, file, file_logger
import threading
from collections import deque
import time
import os
import subprocess
import shlex
import shutil
import register_module

command_que = deque()
command_que_loc = threading.RLock()

stdout_que = deque()
stdout_que_loc = threading.RLock()

stdout_lock = threading.RLock()

# TODO: Implement
def retrieve_additional_command(cmd_name: str):
    logger.debug(f"Retrieving additional command for {cmd_name}")
    m = register_module.load_module(cmd_name)
    if m:
        return (lambda: m('main'))

    modules = register_module.get_modules()
    if cmd_name in modules:
        m = register_module.load_module(cmd_name)
        if m:
            return (lambda: m('main'))
        else:
            logging.error(f"During retrieval of additional commands, and looking through list of modules, {cmd_name} was in the list, but returned None when attempted to load module {cmd_name}")
            logging.error(f" |  name:    {cmd_name}")
            logging.error(f" |  modules: {modules}")

    return None

def command_executer():
    global command_que, stdout_que, command_que_loc, stdout_que_loc
    logger.info("execute service started")
    while True:
        with command_que_loc:
            try:
                cmd = command_que.popleft()
                _args = shlex.split(cmd)
                cmd_name = _args[0]
                file_logger.dev(f"Executing: {cmd}")

                try:
                    PATH = os.environ["PATH"].split(os.pathsep)
                except BaseException as e:
                    logger.exception("An error occured", e)

                try:
                    if os.path.sep in cmd_name or cmd_name.startswith("."):
                        if os.path.exists(cmd_name) and os.access(cmd_name, os.X_OK):
                            exe = cmd_name
                    else:
                        exe = shutil.which(cmd_name)
                    
                    if not exe:
                        custom_executable = retrieve_additional_command(cmd_name)

                        if not custom_executable:
                            output = f"{cmd_name}: Command not found"
                    else:
                        output = subprocess.check_output([exe, *_args[1:]])
                except BaseException as e:
                    logging.exception("An error occured.")

                file_logger.dev(f"Output: {output}")

                with stdout_que_loc:
                    stdout_que.append(output)

            except IndexError:
                time.sleep(0.3)
                pass
        time.sleep(0.01)


def output_service():
    global command_que, stdout_que, command_que_loc, stdout_que_loc
    logger.info("output service started")
    while True:
        with stdout_que_loc:
            with stdout_lock:
                try:
                    output = stdout_que.popleft()
                    print(output)
                    file_logger.dev(f"Output: {output}")
                except IndexError:
                    time.sleep(0.3)
                    pass
        time.sleep(0.01)


def main():
    global ready, ready_l, command_que, stdout_que, command_que_loc, stdout_que_loc
    threading.Thread(
        target=command_executer, daemon=True, name="execute service"
    ).start()
    threading.Thread(target=output_service, daemon=True, name="output service").start()

    while True:
        cmd = input("> ")
        with command_que_loc:
            command_que.append(cmd)

        while len(stdout_que) > 0 or len(command_que) > 0:
            time.sleep(0.01)

        time.sleep(0.4)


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
