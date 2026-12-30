- Only the pytest and vitest adapters run an override suite (`Adapter._suite_invocations`, each
  adapter's `_run_invocations`). Cargo, gradle, xctest and exec run every file, override files
  included, with the project's own command, and `config.load` accepts the override all the same
  (#353). A plan that changes what an override does covers those two adapters, not "every
  adapter". Until #351 lands, exec calls the `run_command` it imported from `.base`, so patching
  `adapters.base.run_command` does not intercept exec's scripts. They run for real.
