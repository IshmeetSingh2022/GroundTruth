import sys

from dotenv import load_dotenv

load_dotenv()

from agent.graph import app


def main():
    if len(sys.argv) < 2:
        print('Usage: python run.py "your research question"')
        sys.exit(1)

    initial = {"question": sys.argv[1], "notes": [], "log": [],
               "draft": "", "critique": "", "revision_count": 0}

    final_state = None
    seen_logs = 0
    for update in app.stream(initial, stream_mode="values"):
        new_logs = update.get("log", [])
        for line in new_logs[seen_logs:]:
            print(f"  • {line}")
        seen_logs = len(new_logs)
        final_state = update

    print("\n" + "=" * 70)
    print(f"CONFIDENCE: {final_state['confidence']:.0%} "
          f"— {final_state['confidence_reason']}")
    print("=" * 70 + "\n")
    print(final_state["draft"])

    print("\n## Sources")
    for i, n in enumerate(final_state["notes"], 1):
        print(f"[{i}] ({n['source_type']}, quality {n['quality']}) {n['source_url']}")


def main_interactive():
    """Bina argument ke chalao to question poochh lega."""
    sys.argv.append(input("Enter research question: "))
    main()


if __name__ == "__main__":
    main() if len(sys.argv) > 1 else main_interactive()