import random
import string


class Selector:
    """Generate unique concrete inputs or OpenSSL keys for a run."""

    def __init__(self, arguments):
        """Initialize deterministic or random input generation."""
        self.arguments = arguments
        self.index = 0
        self.stdins = set()
        self.random = random.Random(arguments.SEED)

    def select(self):
        """Return the next unique instance index and generated input."""
        while True:
            if self.arguments.STDIN_MODE == "hex":
                stdin = "".join(
                    self.random.choice("0123456789abcdef")
                    for _ in range(self.arguments.INPUT_LENGTH * 2)
                )
            else:
                stdin = "".join(
                    self.random.choice(string.printable)
                    for _ in range(self.arguments.INPUT_LENGTH)
                )
            if stdin not in self.stdins:
                break

        self.index += 1
        self.stdins.add(stdin)
        return self.index - 1, stdin

    def save(self):
        """Persist all generated inputs in stable order."""
        from common import FILE_PATH

        with open(FILE_PATH(self.arguments.UUID, "stdins.txt"), "w") as file:
            for stdin in sorted(self.stdins):
                file.write(stdin)
                file.write("\n")
