Contributing to CIP-Core-Xfce
=============================

Contributions to CIP-Core-Xfce are always welcome. This document explains
the general requirements on contributions and the recommended preparation
steps. It also sketches the typical integration process of patches.

Unlike the original isar-cip-core, this contributing have added several refinements to make easier to understand by contributors.


Contribution Checklist
----------------------

- use git to manage your changes [**recomended**]

- add the required copyright header to each new file introduced, see
  [licensing information](README.md#license) [**required**]

- structure patches logically, in small steps [**required**]
    - one separable functionality/fix/refactoring = one patch
    - do not mix those there in a single patch
    - after each patch, the tree still has to build and work, i.e. do not add
      even temporary breakages inside a patch series (helps when tracking down
      bugs)
    - use `git rebase -i` to restructure a patch series

- base patches on top of latest master or - if there are dependencies - on next
  (note: next is an integration branch that may change non-linearly)

- test patches sufficiently (obvious, but...) [**required**]
    - no regressions are caused in affected code
    - the world is still spinning

- add signed-off to all patches [**required**]
    - to certify the "Developer's Certificate of Origin", see below
    - check with your employer when not working on your own!

- post patches to mailing list (**further upstream only in isar-cip-core**) (cip-dev@lists.cip-project.org) [**optional but recommended**]
    - use `git format-patch/send-email` if possible
    - prefix patches with `[isar-cip-core]`, e.g. via
      `git format-patch --subject-prefix="isar-cip-core][PATCH" ...`
    - send patches inline, do not append them
    - no HTML emails!
    - CC people who you think should look at the patches, e.g.
      - someone who wrote a change that is fixed or reverted by you now
      - who commented on related changes in the recent past
      - who otherwise has expertise and is interested in the topic

- post follow-up version(s) if feedback requires this

- send reminder if nothing happened after about a week


AI-assisted contributions
-------------------------

Use of AI assistants, including large language models (LLMs), is entirely
optional. The same contribution requirements apply regardless of the tool
or model used.

- The human submitter is accountable for the entire contribution. Review
  and understand all changes, run tests appropriate to the change, and
  describe the checks performed and any gaps in verification.
- Verify the origin of any incorporated material and your right to submit
  it under the applicable license. Follow the [project licensing rules](README.md#license),
  retain required notices and attributions, and add required copyright
  headers to new files. Resolve any uncertainty about licensing before
  submitting the material.
- The human submitter must personally certify the DCO below and add their
  own `Signed-off-by` trailer. AI assistants must never certify the DCO or
  add a sign-off on a contributor's behalf.
- Disclose substantial AI-generated material in the patch description or
  cover letter. Identify the affected parts and briefly describe the
  assistance. Routine spelling, formatting, and trivial completions do
  not require disclosure.
- Protect sensitive personal information, credentials, and confidential
  data. Keep them out of prompts, uploads, logs, and disclosures. Share
  only the minimum authorized context and redact sensitive details.
- Require explicit authorization before performing destructive operations
  such as deleting data, discarding someone else's work, or formatting a
  device. Follow the [operator security requirements](#operator-security-requirements)
  and the repository's [external access safeguards](AGENTS.md#respect-external-access-restrictions).

The Linux kernel's guidance informed this project's policy and is provided
for reference. [AI Coding Assistants](https://docs.kernel.org/process/coding-assistants.html)

Operator security requirements
------------------------------

- Show the security warning before a build starts with host privileges or
  custom container runtime options. Explain the root-level access granted by
  the system Docker daemon socket and `docker` group. Prefer rootless Podman
  for supported Isar builds and explain that the host kernel is still shared.
  [Docker Engine security](https://docs.docker.com/engine/security/) ·
  [kas container builds](https://kas.readthedocs.io/en/latest/userguide/kas-container.html)
- Warn before a disk is written, formatted, or reset. Identify what will be
  erased and require explicit confirmation. Preserve installer checks for
  mounted and in-use devices, partition identity, and the Calamares final
  confirmation. Revalidate the target after confirmation where the write
  takes place in the same invocation.
- Keep automated authorization explicit and scoped to the invocation. For
  storage writes, tie authorization to the verified device or partition.
  A CI environment, elevated privileges, and missing terminal input do not
  grant authorization. Keep warnings visible in unattended logs.
- Add regression coverage for authorization, refusal, and existing storage
  protections when changing these paths. Run
  `python3 tests/test-operator-safeguards.py` before submitting a change.
  Use disposable disks for integration tests that perform actual writes.

Developer's Certificate of Origin 1.1
-------------------------------------

When signing-off a patch for this project like this

    Signed-off-by: Random J Developer <random@developer.example.org>

using your real name (no pseudonyms or anonymous contributions), you declare the
following:

    By making a contribution to this project, I certify that:

        (a) The contribution was created in whole or in part by me and I
            have the right to submit it under the open source license
            indicated in the file; or

        (b) The contribution is based upon previous work that, to the best
            of my knowledge, is covered under an appropriate open source
            license and I have the right under that license to submit that
            work with modifications, whether created in whole or in part
            by me, under the same open source license (unless I am
            permitted to submit under a different license), as indicated
            in the file; or

        (c) The contribution was provided directly to me by some other
            person who certified (a), (b) or (c) and I have not modified
            it.

        (d) I understand and agree that this project and the contribution
            are public and that a record of the contribution (including all
            personal information I submit with it, including my sign-off) is
            maintained indefinitely and may be redistributed consistent with
            this project or the open source license(s) involved.


Contribution Integration Process
--------------------------------

1. patch reviews performed on mailing list
    * at least by maintainers, but everyone is invited
    * feedback has to consider design, functionality and style
    * simpler and clearer code preferred, even if original code works fine

2. accepted patches merged into next branch

3. further testing done by community, including CI build tests and code
   analyzer runs (not implemented yet)

4. if no new problems or discussions showed up, acceptance into master
    * grace period for master: about 3 days
    * urgent fixes may be applied sooner

github facilities are not used for the review process so that people can follow
all changes and related discussions at a single stop, the mailing list. This
may change in the future if github should improve their email integration.
