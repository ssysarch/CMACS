import re
import subprocess
from collections import defaultdict

import common


class Assembly:
    """Disassemble a binary and map instruction addresses to basic blocks."""

    def __init__(self, arguments):
        """Run objdump, parse functions, and validate requested symbols."""
        self.arguments = arguments

        cmd = ["objdump", "-d", self.arguments.BINARY]
        # Persist disassembly so later debugging can map graph nodes back to the
        # exact binary text used for this run.
        with open(common.ASSEMBLY_PATH(self.arguments.UUID), "w") as stdout:
            subprocess.run(cmd, stdout=stdout, check=True)

        self.jumps = set()
        self.sectionDict = dict()
        self.basicBlocks = dict()
        self.__parse()


    def __parse(self):
        """Parse persisted objdump output into method records."""
        with open(common.ASSEMBLY_PATH(self.arguments.UUID), "r") as assemblyFile:
            assemblyString = assemblyFile.read()
        assemblyList = assemblyString.split('\n\n')
        section = None

        for item in assemblyList:
            if len(item) > 0 and item[0].isnumeric():
                m = method(item, section)
                self.sectionDict[m.name] = m
            elif "Disassembly of section" in item:
                section = item[23:][:-1]

        self.__defineBasicBlocks()
        self.__defineJumps()
        missing = [
            function_name
            for function_name in self.arguments.FUNCTIONS
            if function_name not in self.sectionDict
        ]
        if missing:
            names = ", ".join(missing)
            raise ValueError(f"function(s) not found in binary assembly: {names}")

        self.functions = [
            self.get(functionName) for functionName in self.arguments.FUNCTIONS
        ]


    def __defineBasicBlocks(self):
        """Build a program-counter to basic-block lookup table."""
        basicBlockIndex = 0
        for section in self.sectionDict.values():
            for i, j in section.getBasicBlocks():
                # Store a dense address-to-basic-block lookup because trace rows
                # arrive as program counters, not symbolic block names.
                for x in range(i, j + 1):
                    self.basicBlocks[x] = basicBlockIndex
                    basicBlockIndex += 1


    def __defineJumps(self):
        """Collect jump instruction addresses for segment boundary detection."""
        for section in self.sectionDict.values():
            for jump in section.getJumps():
                self.jumps.add(jump)


    def get(self, method):
        """Return parsed metadata for a function name."""
        return self.sectionDict[method]


    def getIndex(self, pc):
        """Return the basic-block index containing a program counter."""
        return self.basicBlocks[pc] if pc in self.basicBlocks else None


    def isJump(self, adrInt):
        """Return true when an address corresponds to a jump instruction."""
        return adrInt in self.jumps


    def save(self):
        """Write the basic-block mapping for reporting and inspection."""
        reverseBasicBlocks = defaultdict(list)
        for pc, basicBlock in self.basicBlocks.items():
            reverseBasicBlocks[basicBlock].append(str(pc))

        with open(common.FILE_PATH(self.arguments.UUID, "basic_blocks.txt"), "w") as file:
            for basicBlock, pcList in dict(sorted(reverseBasicBlocks.items())).items():
                file.write(str(basicBlock))
                file.write(",")
                file.write(",".join(pcList))
                file.write("\n")



class method:
    """Parsed objdump record for one function/method."""

    def __init__(self, methodString, section=None, offset=0):
        """Parse a single objdump function block."""
        self.section = section
        self.offset = offset
        self.retList = set()
        self.first = None
        self.basicBlocks = []
        self.jumps = []
        self.__parse(methodString)


    def __parse(self, methodString):
        """Extract basic block ranges, jump addresses, and return sites."""
        lines = methodString.splitlines()
        header = lines[0][:-1].split()
        body = lines[1:]

        self.start = header[0]
        self.name = header[1][1:][:-1]

        basicBlockStart = None
        adrInt = None

        for item in body:
            if item.find('...') != -1:
                continue

            # objdump shortens repeated address prefixes; __replace restores the
            # full address before the analyzer sees it.
            srtAdrStr, _hexStr, *asmStr = [s for s in re.split(r"\t+", item)]
            srtAdrStr = re.sub(r" {2,}", "", srtAdrStr)
            asmStr = asmStr or None
            if asmStr:
                asmStr = asmStr[0].replace("  ", " ").split(" ")[0]
            adrInt = self.__convert(self.__replace(srtAdrStr))

            if basicBlockStart is None:
                basicBlockStart = adrInt

            if asmStr and asmStr in common.JUMP_INSTRUCTION_SET:
                self.basicBlocks.append((basicBlockStart, adrInt))
                self.jumps.append(adrInt)
                basicBlockStart = None

            if asmStr and "retq" in asmStr:
                self.retList.add(adrInt)

            if self.first is None:
                self.first = adrInt

        if basicBlockStart is not None:
            self.basicBlocks.append((basicBlockStart, adrInt))


    def __replace(self, srtAdrStr):
        """Restore a full address from objdump's shortened address text."""
        return int(self.start[:-len(srtAdrStr)] + srtAdrStr.replace(':', ''), 16)


    def __convert(self, adrStr):
        """Convert parsed address values to the internal representation."""
        return adrStr


    def getRet(self):
        """Return all return instruction addresses in this function."""
        return self.retList


    def getFirst(self):
        """Return the first instruction address in this function."""
        return self.first


    def getBasicBlocks(self):
        """Return inclusive address ranges for basic blocks."""
        return self.basicBlocks

    def getJumps(self):
        """Return jump instruction addresses in this function."""
        return self.jumps
