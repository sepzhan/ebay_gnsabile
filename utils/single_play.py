import json
import logging
import shutil
from typing import List

from ansible import context, constants as C
from ansible.executor.task_queue_manager import TaskQueueManager
from ansible.inventory.manager import InventoryManager
from ansible.parsing.dataloader import DataLoader
from ansible.playbook.play import Play
from ansible.plugins.callback import CallbackBase
from ansible.vars.manager import VariableManager

from . import RunResult

logger = logging.getLogger(__name__)


class Options:
    pass


def init_options():
    options = Options()
    options.remote_user = C.DEFAULT_REMOTE_USER
    options.connection = C.DEFAULT_TRANSPORT
    options.forks = C.DEFAULT_FORKS
    options.check = False
    options.diff = C.DIFF_ALWAYS
    options.timeout = C.DEFAULT_TIMEOUT
    options.verbosity = C.DEFAULT_VERBOSITY
    context._init_global_context(options)


def run_play(*, sources, play_source) -> List[RunResult]:
    init_options()
    run_results = []

    class ResultCallback(CallbackBase):
        """A sample callback plugin used for performing an action as
           results come in

        If you want to collect all results into a single object for
        processing at the end of the execution, look into utilizing
        the ``json`` callback plugin or writing your own custom callback plugin
        """

        def v2_runner_on_ok(self, result, **kwargs):
            run_result = RunResult.from_ansible_result(result, True)
            run_results.append(run_result)
            host = result._host
            print(json.dumps({host.name: result._result}, indent=4))
            logger.debug(json.dumps({host.name: result._result}, indent=4))

        def v2_runner_on_failed(self, result, ignore_errors=False):
            run_result = RunResult.from_ansible_result(result, False)
            run_results.append(run_result)
            host = result._host
            print(json.dumps({host.name: result._result}, indent=4))
            logger.debug(json.dumps({host.name: result._result}, indent=4))

    # initialize needed objects
    # Takes care of finding and reading yaml, json and ini files
    loader = DataLoader()
    # passwords = dict(conn_pass=conn_pass)

    # Instantiate our ResultCallback for handling results as they come in.
    # Ansible expects this to be one of its main display outlets
    results_callback = ResultCallback()

    # create inventory, use path to host config file as source or hosts
    # in a comma separated string
    if ',' not in sources:
        sources += ','
    inventory = InventoryManager(loader=loader, sources=sources)

    # variable manager takes care of merging all the different sources to
    # give you a unified view of variables available in each context
    variable_manager = VariableManager(loader=loader, inventory=inventory)

    # create data structure that represents our play, including tasks,
    # this is basically what our YAML loader does internally.

    # Create play object, playbook objects use .
    # load instead of init or new methods,
    # this will also automatically create the task objects from
    # the info provided in play_source
    play = Play.load(play_source, variable_manager=variable_manager,
                     loader=loader)

    # Run it - instantiate task queue manager, which takes care of forking
    # and setting up all objects to iterate over host list and tasks
    tqm = None
    try:
        tqm = TaskQueueManager(
            inventory=inventory,
            variable_manager=variable_manager,
            loader=loader,
            # passwords=passwords,
            passwords=None,
            # Use our custom callback instead of the ``default``
            # callback plugin, which prints to stdout
            stdout_callback=results_callback,
        )
        # most interesting data for a play is actually sent to
        # the callback's methods
        tqm.run(play)
    finally:
        # we always need to cleanup child procs and the structures
        # we use to communicate with them
        if tqm is not None:
            tqm.cleanup()

        # Remove ansible tmpdir
        shutil.rmtree(C.DEFAULT_LOCAL_TMP, True)
    return run_results
