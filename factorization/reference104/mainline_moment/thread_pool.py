"""Make API=2 mean one calling sieve worker plus one spawned worker in pinned mainline msiqs."""
import argparse
from pathlib import Path


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('unrecognized mainline scheduler near '+old[:100])
    return source.replace(old,new)


def patched(source):
    # Share the exact task body, including its lock transitions, timing and FIFO publication.
    start=source.index('static void *psiqs_pool_worker(void *argument)')
    execute=source.index('    gcd_task = worker->task == PSIQS_TASK_GCD;',start)
    end=source.index('    pthread_cond_signal(&pool->done);',execute)+len('    pthread_cond_signal(&pool->done);')
    body=source[execute:end]
    body=body.replace('    gcd_task =','    int gcd_task =',1)
    helper='''/* Called with the pool mutex held. The existing task body unlocks during
 * polynomial or GCD work and returns with its publication in the ready FIFO. */
static void psiqs_execute_locked(psiqs_worker_t *worker) {
  psiqs_pool_t *pool = worker->pool;
#ifdef SIQS_TIMING
  int timing = worker->ctx.params.bits >= SIQS_TIMING_MIN_BITS;
  uint64_t active_start = 0, cpu_start = 0;
#endif
'''+body+'\n}\n\n'
    old=source[start:execute].replace('  uint64_t active_start = 0, cpu_start = 0;\n','')
    old=old.replace('    int gcd_task;\n','')
    source=source[:start]+helper+old+'    psiqs_execute_locked(worker);'+source[end:]
    # With API=2 slot zero still actively processes jobs in its own pthread.
    # Slot one has exactly the same independent scratch, but executes on the caller.
    marker='    int error = pthread_create(&worker->thread, NULL, psiqs_pool_worker, worker);'
    source=replace_once(source,marker,'''    if (pool->count == 2U && i == 1U) {
      if (pool->live != 0) { worker->started = 1; pool->live++; }
      continue;
    }
'''+marker)
    marker='      int error = pthread_join(pool->workers[i].thread, NULL);'
    source=replace_once(source,marker,'''      if (pool->count == 2U && i == 1U) {
        pool->workers[i].started = 0;
        continue;
      }
'''+marker)
    # GCD submission is allowed only on a real background thread: a merge may
    # block waiting for that asynchronous job to finish. The upstream caller
    # handles a declined handoff with its synchronous fallback.
    marker='  if (!pool->stop && worker->started && worker->state == PSIQS_IDLE &&'
    source=replace_once(source,marker,'''  if (!(pool->count == 2U && worker->index == 1U) &&
      !pool->stop && worker->started && worker->state == PSIQS_IDLE &&''')
    marker='  while (pool->queued == 0)\n    pthread_cond_wait(&pool->done, &pool->mutex);'
    source=replace_once(source,marker,'''  while (pool->queued == 0) {
    if (pool->count == 2U && pool->workers[1].state == PSIQS_WORK)
      psiqs_execute_locked(pool->workers + 1);
    else
      pthread_cond_wait(&pool->done, &pool->mutex);
  }''')
    return source


def apply(worktree):
    p=Path(worktree)/'psiqs_inc.c'
    if p.parent.resolve()==Path('/private/tmp/asal-reference104-msiqs'):
        raise ValueError('pass a copied source directory')
    source=p.read_text()
    if 'static void psiqs_execute_locked(' in source:
        return
    tmp=p.with_name('psiqs_inc.c.thread-tmp')
    tmp.write_text(patched(source))
    tmp.replace(p)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('worktree',type=Path)
    apply(parser.parse_args().worktree)
