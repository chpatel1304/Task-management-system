from __future__ import annotations
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from database import init_db
from models import ValidationError
from repository import TaskRepository


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

PRIORITY_ICONS = {"high": "🔴", "medium": "🟡", "low": "🟢"}
STATUS_ICONS = {"pending": "⏳", "in_progress": "🔄", "completed": "✅"}
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
CYAN = "\033[36m"


def _color(text: str, code: str) -> str:
    """Wrap *text* in ANSI escape *code* when stdout is a tty."""
    if sys.stdout.isatty():
        return f"{code}{text}{RESET}"
    return text


def _header(text: str) -> None:
    print(_color(f"\n  {text}", BOLD + CYAN))
    print(_color("  " + "─" * (len(text) + 2), DIM))


def _print_task_row(task) -> None:
    p_icon = PRIORITY_ICONS.get(task.priority, "❓")
    s_icon = STATUS_ICONS.get(task.status, "❓")
    due = f"  due: {task.due_date}" if task.due_date else ""
    id_str = _color(f"#{task.id:<4}", BOLD)
    title = _color(task.title, BOLD)
    meta = _color(f"[{task.status}]{due}", DIM)
    print(f"  {id_str} {p_icon} {s_icon}  {title}  {meta}")


def _print_task_detail(task) -> None:
    _header(f"Task #{task.id}")
    rows = [
        ("Title", task.title),
        ("Description", task.description or "(none)"),
        ("Status", f"{STATUS_ICONS.get(task.status, '')} {task.status}"),
        ("Priority", f"{PRIORITY_ICONS.get(task.priority, '')} {task.priority}"),
        ("Due Date", task.due_date or "(none)"),
        ("Created At", task.created_at),
    ]
    for label, value in rows:
        print(f"  {_color(label + ':', BOLD):<22} {value}")
    print()


def _err(msg: str) -> None:
    print(_color(f"  ✗ Error: {msg}", RED), file=sys.stderr)


def _ok(msg: str) -> None:
    print(_color(f"  ✓ {msg}", GREEN))


# ---------------------------------------------------------------------------
# Argument parsing (stdlib only — no argparse)
# ---------------------------------------------------------------------------

def _parse_flags(args: list[str]) -> tuple[list[str], dict[str, str]]:
    """
    Split *args* into positional args and --key=value / --key value flags.
    Boolean flags (--flag with no value) are stored as the string "true".
    """
    positional: list[str] = []
    flags: dict[str, str] = {}
    i = 0
    while i < len(args):
        arg = args[i]
        if arg.startswith("--"):
            if "=" in arg:
                key, _, val = arg[2:].partition("=")
                flags[key] = val
            elif i + 1 < len(args) and not args[i + 1].startswith("--"):
                flags[arg[2:]] = args[i + 1]
                i += 1
            else:
                flags[arg[2:]] = "true"
        else:
            positional.append(arg)
        i += 1
    return positional, flags


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_add(args: list[str], repo: TaskRepository) -> int:
    """
    add --title=<title> [--description=<desc>] [--priority=low|medium|high]
        [--status=pending|in_progress|completed] [--due=YYYY-MM-DD]
    """
    _, flags = _parse_flags(args)

    if "help" in flags:
        print(__doc__)
        print("  add --title=\"Buy groceries\" --priority=high --due=2025-12-31")
        return 0

    title = flags.get("title") or flags.get("t")
    if not title:
        _err("--title is required. Example: python cli.py add --title=\"My task\"")
        return 1

    try:
        task = repo.create(
            title=title,
            description=flags.get("description", flags.get("desc", "")),
            priority=flags.get("priority", "medium"),
            status=flags.get("status", "pending"),
            due_date=flags.get("due") or flags.get("due-date") or None,
        )
    except ValidationError as exc:
        _err(str(exc))
        return 1

    _ok(f"Task created!")
    _print_task_detail(task)
    return 0


def cmd_list(args: list[str], repo: TaskRepository) -> int:
    """
    list [--status=<status>] [--priority=<priority>]
    """
    _, flags = _parse_flags(args)

    if "help" in flags:
        print("  list [--status=pending|in_progress|completed] [--priority=low|medium|high]")
        return 0

    try:
        tasks = repo.list_tasks(
            status=flags.get("status"),
            priority=flags.get("priority"),
        )
    except ValidationError as exc:
        _err(str(exc))
        return 1

    if not tasks:
        print(_color("  No tasks found.", DIM))
        return 0

    filters = []
    if flags.get("status"):
        filters.append(f"status={flags['status']}")
    if flags.get("priority"):
        filters.append(f"priority={flags['priority']}")
    filter_str = f"  ({', '.join(filters)})" if filters else ""
    _header(f"Tasks{filter_str}  — {len(tasks)} found")
    for task in tasks:
        _print_task_row(task)
    print()
    return 0


def cmd_get(args: list[str], repo: TaskRepository) -> int:
    """
    get <id>
    """
    positional, flags = _parse_flags(args)

    if "help" in flags or not positional:
        print("  get <task_id>   Example: python cli.py get 3")
        return 0

    try:
        task_id = int(positional[0])
    except ValueError:
        _err(f"Task ID must be an integer, got: {positional[0]!r}")
        return 1

    task = repo.get_by_id(task_id)
    if task is None:
        _err(f"Task #{task_id} not found.")
        return 1

    _print_task_detail(task)
    return 0


def cmd_update(args: list[str], repo: TaskRepository) -> int:
    """
    update <id> [--title=<title>] [--description=<desc>]
                [--status=<status>] [--priority=<priority>] [--due=YYYY-MM-DD]
    """
    positional, flags = _parse_flags(args)

    if "help" in flags or not positional:
        print("  update <id> [--title=...] [--description=...] [--status=...] [--priority=...] [--due=...]")
        return 0

    try:
        task_id = int(positional[0])
    except ValueError:
        _err(f"Task ID must be an integer, got: {positional[0]!r}")
        return 1

    update_fields: dict = {}
    if "title" in flags:
        update_fields["title"] = flags["title"]
    if "description" in flags or "desc" in flags:
        update_fields["description"] = flags.get("description", flags.get("desc", ""))
    if "status" in flags:
        update_fields["status"] = flags["status"]
    if "priority" in flags:
        update_fields["priority"] = flags["priority"]
    if "due" in flags or "due-date" in flags:
        update_fields["due_date"] = flags.get("due") or flags.get("due-date")

    if not update_fields:
        _err("No fields to update. Use --title, --description, --status, --priority, or --due.")
        return 1

    try:
        task = repo.update(task_id, **update_fields)
    except ValidationError as exc:
        _err(str(exc))
        return 1

    if task is None:
        _err(f"Task #{task_id} not found.")
        return 1

    _ok("Task updated!")
    _print_task_detail(task)
    return 0


def cmd_done(args: list[str], repo: TaskRepository) -> int:
    """
    done <id>  — Mark a task as completed.
    """
    positional, flags = _parse_flags(args)

    if "help" in flags or not positional:
        print("  done <task_id>   Example: python cli.py done 5")
        return 0

    try:
        task_id = int(positional[0])
    except ValueError:
        _err(f"Task ID must be an integer, got: {positional[0]!r}")
        return 1

    task = repo.mark_complete(task_id)
    if task is None:
        _err(f"Task #{task_id} not found.")
        return 1

    _ok(f"Task #{task_id} marked as completed ✅")
    return 0


def cmd_reopen(args: list[str], repo: TaskRepository) -> int:
    """
    reopen <id>  — Mark a completed task back to pending.
    """
    positional, flags = _parse_flags(args)

    if "help" in flags or not positional:
        print("  reopen <task_id>   Example: python cli.py reopen 5")
        return 0

    try:
        task_id = int(positional[0])
    except ValueError:
        _err(f"Task ID must be an integer, got: {positional[0]!r}")
        return 1

    task = repo.mark_incomplete(task_id)
    if task is None:
        _err(f"Task #{task_id} not found.")
        return 1

    _ok(f"Task #{task_id} reopened ⏳")
    return 0


def cmd_delete(args: list[str], repo: TaskRepository) -> int:
    """
    delete <id>
    """
    positional, flags = _parse_flags(args)

    if "help" in flags or not positional:
        print("  delete <task_id>   Example: python cli.py delete 3")
        return 0

    try:
        task_id = int(positional[0])
    except ValueError:
        _err(f"Task ID must be an integer, got: {positional[0]!r}")
        return 1

    # Confirm deletion when running interactively
    if sys.stdin.isatty():
        confirm = input(
            _color(f"  ⚠  Delete task #{task_id}? This cannot be undone. [y/N] ", YELLOW)
        ).strip().lower()
        if confirm not in ("y", "yes"):
            print(_color("  Aborted.", DIM))
            return 0

    deleted = repo.delete(task_id)
    if not deleted:
        _err(f"Task #{task_id} not found.")
        return 1

    _ok(f"Task #{task_id} deleted.")
    return 0


def cmd_help(_args, _repo) -> int:
    print(__doc__)
    return 0


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

COMMANDS = {
    "add": cmd_add,
    "list": cmd_list,
    "get": cmd_get,
    "update": cmd_update,
    "done": cmd_done,
    "reopen": cmd_reopen,
    "delete": cmd_delete,
}


def main() -> int:
    init_db()
    repo = TaskRepository()

    raw_args = sys.argv[1:]
    if not raw_args or raw_args[0] in ("-h", "--help"):
        cmd_help([], repo)
        return 0

    command = raw_args[0].lower()
    rest = raw_args[1:]

    handler = COMMANDS.get(command)
    if handler is None:
        _err(f"Unknown command: {command!r}")
        print(f"  Run `python cli.py help` to see available commands.")
        return 1

    return handler(rest, repo)


if __name__ == "__main__":
    sys.exit(main())