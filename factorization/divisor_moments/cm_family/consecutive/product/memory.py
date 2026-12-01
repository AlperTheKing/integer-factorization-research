"""One fresh process per arm and repeat; rusage is process-wide."""
import os
import sys

methods = ["direct48","deriv48","direct256","deriv256","direct1024","deriv1024","edwards"]
unit = 1 if sys.platform == "darwin" else 1024
print("pass\tarm\tpeak_rss_bytes")
for rep in range(3):
    for i in range(len(methods)):
        index=(i+2*rep)%len(methods)
        args=[sys.argv[1],"memory",sys.argv[2],str(index)]
        pid=os.posix_spawn(args[0],args,os.environ)
        _,status,usage=os.wait4(pid,0)
        if status!=0:
            raise RuntimeError((args,status))
        print(rep,methods[index],usage.ru_maxrss*unit,sep="\t")
