"""Send a Python file to the running Unreal Editor via Python remote execution."""
import sys, time
sys.path.insert(0, r"C:\Program Files\Epic Games\UE_5.9\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python")
import remote_execution as rex
script = sys.argv[1]
r = rex.RemoteExecution(); r.start()
t = time.time()
while not r.remote_nodes and time.time() - t < 10:
    time.sleep(0.2)
if not r.remote_nodes:
    print("NO_EDITOR_FOUND"); r.stop(); sys.exit(2)
r.open_command_connection(r.remote_nodes[0]["node_id"])
res = r.run_command("exec(open(r'%s').read())" % script.replace("\\", "/"), exec_mode=rex.MODE_EXEC_STATEMENT)
print(res); r.stop()
