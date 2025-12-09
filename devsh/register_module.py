import tempfile
from conf_logging import logger, file_logger
import subprocess
import os
import pathlib

shpath = pathlib.Path(__file__).parent

class Module:
    def __init__(self, data: str):
        self.data = data
        self.functions = {}
        
        cur_func = None
        for line in data.splitlines():
            if line.startswith("# "):
                if cur_func is None:
                    raise ValueError("Code outside function definition")
                self.functions[cur_func] += f"\n{line.removeprefix('# ')}"
            else:
                cur_func = line.strip()

    def __call__(self, function: str):
        if not self.functions.get(function):
            logger.error(f"Function {function} not found in module")
            return None

        tf = tempfile.NamedTemporaryFile(mode="w", prefix = 'module_', suffix='.mod')

        with open(tf.name, 'w') as f:
            f.write(self.functions[function])

        os.chmod(f.name, 0o700)

        out = subprocess.check_output(['bash', '-c', tf.name])

        tf.close()
        return out

def register_module(code: str, module_name: str):
    logger.debug("Registering a module.")
    try:
        if not os.path.exists(shpath / "modules"):
            os.mkdir(shpath / "modules")

        if os.path.exists(shpath / "modules" / f"module_{module_name}.mod"):
            logger.warning(f"Module {module_name} already exists. Overwriting.")
            os.remove(shpath / "modules" / f"module_{module_name}.mod")

        with open(shpath / "modules" / f"module_{module_name}.mod", 'w') as f:
            f.write(code)
    except Exception as e:
        logger.exception("An error occured during registering of a module.")        

def load_module(name: str):
    logger.debug("Loading a module.")
    try:
        if not os.path.exists(shpath / "modules"):
            os.mkdir(shpath / "modules")

        if not os.path.exists(shpath / "modules" / f"module_{name}.mod"):
            return None
        
        with open(shpath / "modules" / f"module_{name}.mod", 'r') as f:
            code = f.read()

        return Module(code)
    except Exception as e:
        logger.exception("An error occured during loading of a module.")

def get_modules() -> list[str]:
    module_names = []
    try:
        if not os.path.exists(shpath / "modules"):
            os.mkdir(shpath / "modules")
        
        for f in os.listdir(shpath / "modules"):
            if f.endswith(".mod"):
                module_names.append(f.removesuffix('.mod').removeprefix("module_"))

        return module_names
    except Exception as e:
        logger.exception("An error occured during getting of modules.")
    
    return []
