- Code that runs in the ledger service judges a guest's baseline or advance claim, so it must not
  use `ledger.claim_is_stale` as is. Its same-hostname branch calls `os.kill` on a pid that lives
  in the guest, which is wrong whenever a guest shares the host's name (a container with the
  host's UTS namespace). Judge by age alone (`claim_is_old`, from #337), the rule
  `claim_is_stale` already applies across hosts. In tests, a claim from `socket.gethostname()`
  with a dead pid and age 0, and one with `os.getpid()` and age 61 minutes, separate the two rules:
  `claim_is_stale` gives `True` and `False`, age alone the reverse.
