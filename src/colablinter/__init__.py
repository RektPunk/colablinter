from IPython.core.interactiveshell import InteractiveShell

from colablinter.logger import logger as _logger
from colablinter.magics import ColabLinterMagics


def load_ipython_extension(ipython: InteractiveShell) -> None:
    unload_ipython_extension(ipython)

    magics = ColabLinterMagics(shell=ipython)
    ipython.register_magics(magics)
    magics.enable_autofix()
    _logger.info("All commands registered.")


def unload_ipython_extension(ipython: InteractiveShell) -> None:
    magics = ipython.magics_manager.registry.get(ColabLinterMagics.__name__)
    if magics is not None:
        magics.disable_autofix()
