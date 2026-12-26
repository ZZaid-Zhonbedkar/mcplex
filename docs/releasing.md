# Releasing MCPlex

MCPlex uses semantic version tags. A tag push builds the wheel and source
distribution, validates both artifacts, publishes them to PyPI through Trusted
Publishing, and creates a matching GitHub Release with the artifacts attached.

## Release checklist

1. Merge changes into `master` after CI is green.
2. Update the version in `pyproject.toml` using PEP 440 notation.
3. Create and push a tag matching the version:

   ```bash
   git tag v0.1.0a1
   git push origin v0.1.0a1
   ```

4. Monitor the `Release` workflow.
5. Confirm the package on PyPI and the attached GitHub Release assets.

Use a PEP 440 prerelease tag such as `v0.1.0a1` for an alpha or beta. The
workflow marks alpha, beta, release-candidate, and hyphenated tags as
prereleases automatically. The tag version must exactly match `pyproject.toml`.

## Required repository setup

The PyPI project must trust this GitHub repository and the `Release` workflow as
a Trusted Publisher. Configure these exact values on PyPI:

- Owner: `ZZaid-Zhonbedkar`
- Repository: `mcplex`
- Workflow filename: `release.yml`
- Environment: `release`
- Project name: `mcplex-gateway`

The GitHub environment named `release` should be protected with an approval
rule before stable releases are published. PyPI matches the complete OIDC
claim set, including the environment name; a mismatch produces
`invalid-publisher`.

