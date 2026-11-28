"""Step 2 check: call each tool by hand (no LLM) and print exactly what the model would see.

Run: python test_tools.py
"""
from tools import TOOL_SCHEMAS, TOOLS, grep, list_files, read_file


def show(title, result):
    """Print one test's title and the tool's raw output."""
    print(f"\n=== {title} ===")
    print(result)


# list_files
show("list_files('**/*.java')", list_files("**/*.java"))
show("list_files('**/*.py')  -> no match", list_files("**/*.py"))

# grep
show("grep('extends Piece')", grep("extends Piece"))
show("grep('extends piece')  -> case-sensitive, no match", grep("extends piece"))
show("grep('checkmate_xyz')  -> no match", grep("checkmate_xyz"))

# read_file
show("read_file('src/main/Main.java')  -> whole file", read_file("src/main/Main.java"))
show("read_file('src/main/Board.java', 1, 10)", read_file("src/main/Board.java", 1, 10))
show("read_file('src/main/Nope.java')  -> not found", read_file("src/main/Nope.java"))

# registry: the loop will look tools up by name exactly like this
show("TOOLS['grep']('class Board')", TOOLS["grep"]("class Board"))
show("schema names", [s["function"]["name"] for s in TOOL_SCHEMAS])
