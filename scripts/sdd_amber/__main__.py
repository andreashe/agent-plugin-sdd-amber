"""``python -m sdd_amber`` entry point."""
import sys

if __name__ == "__main__":
    if sys.argv[1:2] == ["hook"]:
        # Hooks run on every tool call: skip the command registry and the argument parser.
        from sdd_amber.hooks.dispatch import main as hook_main
        sys.exit(hook_main(sys.argv[2:]))
    from sdd_amber.cli import main
    sys.exit(main())
