"""Execute project imports and external unittests in a fresh restricted container."""

import json

from nina.sps.layers.verification.modules.test_orchestration.container import test_command

# In-memory loader avoids project mounts, temp paths, and host writes.
HARNESS = """import contextlib,io,json,sys,time,unittest,importlib.abc,importlib.util
files=json.load(sys.stdin)
modules={name[:-3]:source for name,source in files.items()}
tests=sorted(name for name in modules if name.casefold().startswith('test_'))
class Loader(importlib.abc.MetaPathFinder,importlib.abc.Loader):
    def find_spec(self,fullname,path=None,target=None):
        if fullname in modules:
            return importlib.util.spec_from_loader(fullname,self)
    def create_module(self,spec):
        return None
    def exec_module(self,module):
        module.__file__=module.__name__+'.py'
        exec(compile(modules[module.__name__],module.__file__,'exec'),module.__dict__)
sys.meta_path.insert(0,Loader())
log=io.StringIO()
start=time.monotonic()
ids=[]
with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
    suite=unittest.TestSuite()
    for name in tests:
        suite.addTests(unittest.defaultTestLoader.loadTestsFromName(name))
    class Result(unittest.TextTestResult):
        def startTest(self,test):
            ids.append(test.id())
            super().startTest(test)
    result=unittest.TextTestRunner(stream=log,resultclass=Result,verbosity=2).run(suite)
print(json.dumps(dict(ids=sorted(ids),failed=len(result.failures)+len(result.errors)+len(result.unexpectedSuccesses),skipped=len(result.skipped)+len(result.expectedFailures),ok=result.wasSuccessful(),ms=round((time.monotonic()-start)*1000),log=log.getvalue()[-3000:])))
"""


def command(name, files):
    args = test_command(name)
    args[-1] = HARNESS
    return args, json.dumps(files).encode()
