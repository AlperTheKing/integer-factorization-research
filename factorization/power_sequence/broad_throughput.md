# Independent-input parallel throughput

The batch runner launches one native single-worker factoring process per input shard. All methods receive the same fresh integers in the same order for each shard count and rotation. Shards are disjoint, with shuffled warm and formal streams distributed round-robin. After every process has returned its warm-up outputs, the runner releases all formal streams. The batch clock ends once every process has delivered its final answers and exited. It includes I/O and final teardown. The separate startup figure includes process launches and warm-ups. There is one resident method per process, with its own tables. [Runner and supported policies](broad_throughput.py)

Every delivered prime vector and its A4 call count are checked against the panel labels. `sum_call_cpu_ns` adds the process-CPU intervals of the formal requests. The sum of the processes' individual peak RSS values is an upper bound on their combined simultaneous footprint. `scaling` is the ratio of the one-worker and multiworker median batch times for the same method and panel. The processes operate on different integers; this measures throughput for a queue of requests.

After building all required solvers, run from the study directory. Select a fresh output directory for each panel. Include worker count one to establish the scaling reference.

~~~sh
python3 -B broad_throughput.py --inputs e_inputs.tsv.gz --out batch_e \
  --methods full-brent layered image-brent brent --workers 1 2 4 --rotations 3
~~~
