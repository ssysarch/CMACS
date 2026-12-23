import common
from hashlib import sha256


class Analyzer:
    """Convert one gem5 trace directory into basic-block access hashes."""

    def __init__(self, arguments, assembly, index):
        """Prepare analysis state for one completed gem5 instance."""
        self.arguments = arguments
        self.assembly = assembly
        self.index = index
        self.stack = 0
        self.results = []


    def run(self):
        """Merge cache traces by tick and return hash paths by cache level."""
        iCacheTrace = self.__openCacheTrace(common.ICACHE_PATH(self.arguments.UUID, self.index))
        cacheTraceDict = {}
        hashListDict = {}
        # The icache stream drives time; each data/cache stream is advanced up
        # to the current icache tick so accesses are attributed in order.
        # TODO: Temporary solution for callq being included. Find better way.
        skip = False

        for k, v in common.TARGET_CACHE_FILES.items():
            cacheTraceDict[k] = self.__openCacheTrace(common.FILE_INDEX_PATH(self.arguments.UUID, self.index, v))
            hashListDict[k] = {
                "data": None,
                "accessList": [],
                "currIndex": None,
                "indexCount": 0,
                "hashList": []
            }

            line = cacheTraceDict[k].readline()
            if len(line) > 1:
                # Hold one lookahead row per cache level so the merge loop can
                # advance each stream independently.
                dpc, dpaddr, dvaddr, dtick, dstat = line[:-1].split(',')
                hashListDict[k]["data"] = (dpc, dpaddr, dvaddr, dtick, dstat)

        try:
            for line in iCacheTrace:
                if len(line) > 0:
                    pc, _, _, tick, _ = line[:-1].split(',')

                    if self.__inFunction(pc):
                        # Stack depth gates collection to the requested function
                        # region, while allowing nested calls to remain inside.
                        if self.stack == 0:
                            skip = True
                        self.stack += 1

                    # TODO: Check if <= or < or tick comparison.
                    for k, v in hashListDict.items():
                        clearSkip = False

                        while hashListDict[k]["data"] is not None and int(hashListDict[k]["data"][3]) <= int(tick):
                            if self.stack > 0 and not skip:
                                dpc, dpaddr, dvaddr, _, dstat = hashListDict[k]["data"]

                                idpc = int(dpc)
                                index = self.assembly.getIndex(idpc)
                                isJump = self.assembly.isJump(idpc)

                                # Start a new segment whenever the basic block
                                # changes, or when a branch boundary is observed.
                                if (index != v["currIndex"] or isJump) and index is not None:
                                    if v["currIndex"] is not None:
                                        v["hashList"].append((v["currIndex"], self.__hash(v["accessList"])))
                                        v["accessList"] = []
                                    v["currIndex"] = index
                                    v["indexCount"] += 1

                                v["accessList"].append((dpc, dpaddr, dvaddr, dstat))

                            line = cacheTraceDict[k].readline()
                            if len(line) > 1:
                                dpc, dpaddr, dvaddr, dtick, dstat = line[:-1].split(',')
                                hashListDict[k]["data"] = (dpc, dpaddr, dvaddr, dtick, dstat)
                            else:
                                hashListDict[k]["data"] = None

                            clearSkip = True

                        if clearSkip:
                            skip = False

                    if self.__outFunction(pc):
                        self.stack -= 1
        finally:
            iCacheTrace.close()
            for cacheTrace in cacheTraceDict.values():
                cacheTrace.close()

        for k, v in hashListDict.items():
            # Flush the final open segment for each cache level.
            if len(v["hashList"]) != v["indexCount"]:
                v["hashList"].append((v["currIndex"], self.__hash(v["accessList"])))

        return {k: v["hashList"] for k, v in hashListDict.items()}


    def __openCacheTrace(self, path):
        """Open a cache CSV trace for streaming."""
        return open(path, 'r')


    def __inFunction(self, pc):
        """Return true when the icache PC enters a target function."""
        # TODO: Could improve the algorithm in this one. Don't need to iterate everything. Maybe combine sets
        intPc = int(pc)

        for function in self.assembly.functions:
            if intPc == function.getFirst():
                return True
        return False


    def __outFunction(self, pc):
        """Return true when the icache PC reaches a target return site."""
        # TODO: Could improve the algorithm in this one. Don't need to iterate everything. Maybe combine sets
        intPc = int(pc)

        for function in self.assembly.functions:
            if intPc in function.getRet():
                return True
        return False


    def __hash(self, accessList):
        """Hash the access sequence for one basic-block segment."""
        return sha256(str(accessList).encode()).hexdigest()
