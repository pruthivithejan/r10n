# Code of Conduct

## Our Pledge

We as contributors and maintainers pledge to make participation in r10n a harassment-free experience for everyone, regardless of age, body size, disability, ethnicity, gender identity and expression, level of experience, nationality, personal appearance, race, religion, or sexual identity and orientation.

## Our Standards

### Positive Behavior

- Using welcoming and inclusive language
- Being respectful of differing viewpoints and experiences
- Gracefully accepting constructive criticism
- Focusing on what is best for the community
- Showing empathy towards other community members

### Unacceptable Behavior

- Trolling, insulting/derogatory comments, and personal or political attacks
- Public or private harassment
- Publishing others' private information without explicit permission
- Other conduct which could reasonably be considered inappropriate

## Development Standards

### Code Quality

1. **Explicit types, effects, and errors**: Declare parameter/return types,
   `needs { ... }` effects, and `fails { ... }` error types clearly in Blood.
   ```blood
   pub fn load(path: str) -> str needs { std.sys.Fs } fails { std.sys.IoError } {
       std.sys.Fs.read_text(path)?
   }
   ```

2. **Actionable error messages**: Return specific error structs with helpful,
   user-facing context.
   ```blood
   fail PdfError { message: "template PDF not found: ${path}" }
   ```

3. **Hermetic services**: Model external boundaries (filesystem, network,
   process, secrets, SMTP, video encoding, shaping) through Blood `service` /
   `layer` interfaces so tests stay isolated and deterministic.

### Testing Requirements

- Add unit tests alongside each module as `*_tests.blood`
- Never touch real user settings, credentials, or send real email in tests
- Run checks before committing:
  ```bash
  blood check
  blood test
  blood lint
  blood build r10n.main -o ./r10n
  ```

### untangle-codebase

Use this guideline when undertaking a codebase-wide refactor, optionally focused
on a particular area. Preserve observable behavior except for bugs fixed by the
structural changes. Work in small, independently verified units.

1. **Agree on scope.** In addition to untangling, ask whether to remove comments
   that only restate the code and whether to remove tests that cannot catch a
   real bug or repair tests that fail without one. Only perform the selected
   optional work.
2. **Audit before editing.** Record hidden dependencies, duplicated rules,
   implicit ordering and related code scattered across modules; unnecessary
   dependencies on internals or volatile details; and unused wrappers,
   extension points and dead code. Record special cases, including single-value
   branches, caller-specific parameters, swallowed exceptions, retries, sleeps
   and disabled tests. Check whether each serves a real requirement before
   changing it.
3. **Redesign around change.** Put rules that change together together, separate
   those that change independently, and depend on stable contracts. Consider
   namespaces, service/layer boundaries, public APIs, and error types.
4. **Implement and verify.** Apply the decisions in focused steps, retaining
   compatibility cases that remain necessary. Check behavior at each step and
   keep a regression safety net. If comment cleanup was selected, retain
   explanations of external constraints and remove comments made redundant by
   the code. If test cleanup was selected, do it last: retain tests that detect
   observable regressions and rewrite tests coupled to implementation details.
5. **Review again.** Re-examine the dependency graph and remaining special
   cases, involve independent reviewers or agents when available, and repeat
   for issues worth fixing. Run the relevant checks and verify the actual output
   before declaring the work complete.

### Commit Messages

Use conventional commits format:

```
<type>(<scope>): <description>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `refactor`: Code refactoring
- `test`: Adding tests
- `chore`: Maintenance

Examples:
```
feat(automations): add PDF preview alignment option
fix(contacts): handle international phone formats
docs(automations): update video prerequisite notes
```

### Pull Request Process

1. Update documentation in `docs/` for any user-visible changes
2. Add tests in `*_tests.blood` for new functionality
3. Ensure `blood check` passes
4. Ensure `blood test` passes
5. Ensure `blood lint` passes
6. Ensure `blood build r10n.main -o ./r10n` succeeds

## Enforcement

Project maintainers are responsible for clarifying standards and are expected to take appropriate action in response to any unacceptable behavior.

Maintainers have the right to remove, edit, or reject comments, commits, code, wiki edits, issues, and other contributions that do not align with this Code of Conduct.

## Attribution

This Code of Conduct is adapted from the [Contributor Covenant](https://www.contributor-covenant.org/), version 2.0.

## Contact

For questions about this Code of Conduct, open an issue at [GitHub Issues](https://github.com/pruthivithejan/r10n/issues).
