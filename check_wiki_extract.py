import sys
from utils.wikipedia_api import search_wikipedia, get_wikipedia_extract


def check(title: str, needles: list[str]) -> None:
    res = search_wikipedia(title, max_results=1)
    print(f"\nSearch: {title}")
    print("Top result:", res[0] if res else None)
    if not res:
        return
    pid = res[0].get("pageid")
    extract = get_wikipedia_extract(pid, max_chars=12000).lower()
    print("pageid", pid, "extract_len", len(extract))
    for n in needles:
        print(f"  {n!r} =>", n.lower() in extract)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    needles = [
        "sold",
        "sale",
        "acquired",
        "acquisition",
        "consortium",
        "1.78",
        "1.63",
        "royal challengers bengaluru",
        "aditya",
        "birla",
        "blackstone",
        "times of india",
        "bolt",
    ]

    check("Rajasthan Royals", needles)
    check("Royal Challengers Bengaluru", needles)


if __name__ == "__main__":
    main()

