# Releasing MCPlex

MCPlex uses semantic version tags. A tag push builds the wheel and source
distribution, validates both artifacts, and creates a matching GitHub Release
with the artifacts attached.

## Release checklist

1. Merge changes into `master` after CI is green.
2. Update the version in `pyproject.toml` using PEP 440 notation.
3. Create and push a tag matching the version:

   ```bash
   git tag v0.1.0a1
   git push origin v0.1.0a1
   ```

4. Monitor the `Release` workflow.
5. Confirm the attached GitHub Release assets.

Use a PEP 440 prerelease tag such as `v0.1.0a1` for an alpha or beta. The
workflow marks alpha, beta, release-candidate, and hyphenated tags as
prereleases automatically. The tag version must exactly match `pyproject.toml`.

## Release protection

The GitHub `release` environment can still be protected with an approval rule
before stable GitHub Releases are created.

