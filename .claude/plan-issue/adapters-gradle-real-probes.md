- Real Gradle can be probed here, offline: a Gradle 8.14.3 distribution is cached under
  `/mnt/lima-cache-1/gradle/wrapper/dists/gradle-8.14.3-bin/*/gradle-8.14.3/bin/gradle` and a
  JDK is at `/opt/jdk`. Run it in a scratch `java` project outside the repo with an isolated
  `GRADLE_USER_HOME`. Maven Central is blocked by the egress proxy (403), so any external
  dependency fails resolution, which is how #322 captured `Could not resolve …` / `Could not
  find …` output verbatim. Gradle writes `FAILURE:` and `* What went wrong:` to **stderr**
  and the `> Task …` lines to stdout. Once #322 lands
  (`tasks/issue-322-gradle-dependency-unresolved.md`), gradle is tested end to end through
  `tests/fake_gradle.py` and the `repo_gradle` fixture (`case:` lines in `*.kt`,
  `unresolved:` lines in `*.kts`). Its Kotlin sources still need real `package` / `class` /
  `@Test fun` lines, because collection is the adapter's source grep.
