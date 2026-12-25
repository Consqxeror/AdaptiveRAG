import threading
from . import store
from .main import run_worker
if __name__=='__main__':
    store.init();run_worker(threading.Event())
