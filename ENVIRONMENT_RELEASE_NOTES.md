# Portable environment copy

The original study sealed environment/a3/build_env.sh and environment/a3/freeze.txt before its recorded sessions. Their original hashes remain in results/freeze-amendment-3.json. Public copies remove the historical workstation location, so their bytes do not satisfy that original seal. RELEASE_TRANSFORMATIONS.json gives the exact original, received-release and candidate hashes. These are distribution changes, not a new execution seal or fresh experimental validation.

The setup adapter requires PBT_SOURCE_CACHE to name an absolute directory holding saviravi__hypothesis and saviravi__mutmut. It retains the original full-commit checks before installation. The received redacted freeze file contains file://<workspace>/ placeholders and is a historical dependency inventory, not an installable requirements file. Requirements and full source-commit checks are in the setup script. No environment build or new experimental run has been performed for this adapter.

Shell syntax, missing-variable rejection and relative-path rejection have been checked. Full clean installation and remaining source review are open. The adapter writes freeze.txt when actually run, as the original did; preserve the historical freeze before any separately authorized environment rebuild.
