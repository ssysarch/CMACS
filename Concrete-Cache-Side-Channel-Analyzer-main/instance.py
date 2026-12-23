from extractor import Extractor
from analyzer import Analyzer
from shutil import rmtree
import common


class Instance:
    """One gem5 execution and trace-analysis unit."""

    def __init__(self, arguments, assembly, stdin, index):
        """Bind shared run state to one generated input."""
        self.arguments = arguments
        self.assembly = assembly
        self.stdin = stdin
        self.stage = 0
        self.index = index

    
    def run(self):
        """Create the instance directory, run gem5, and analyze traces."""
        common.CREATE_FOLDER(common.INDEX_PATH(self.arguments.UUID, self.index))

        extractor = Extractor(self.arguments, self.index, self.stdin)
        extractor.run()

        analyzer = Analyzer(self.arguments, self.assembly, self.index)

        return (self.index, analyzer.run())

    def delete(self):
        """Remove this instance's raw gem5 directory."""
        rmtree(common.INDEX_PATH(self.arguments.UUID, self.index))
