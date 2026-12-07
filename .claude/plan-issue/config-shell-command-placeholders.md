- A `tdd.toml` command that takes a placeholder (#320's `[run] pre_start` with `{plan}`) is a
  shell string, so fill it with `command.replace("{plan}", shlex.quote(value))`, never
  `str.format`: shell text carries other braces (`${VAR:-x}`, `awk '{print}'`) and `format`
  raises `KeyError` on them (probed). Pin both traps in one RED: a value with a space and a
  `${UNSET:-kept}` in the same command. For a command's output in an envelope, use
  `adapters.base.clip_failure` (keeps both ends); `health_command`'s `[-4000:]` drops the head.
  Name the command in `error` with `adapters.base.command_failure`.
