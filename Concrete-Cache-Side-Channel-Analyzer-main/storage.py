import common
from hashlib import sha256


class Storage:
    """Aggregate access-hash paths into a cache-level graph."""

    def __init__(self, arguments):
        """Create an empty graph for one cache level."""
        # NetworkX is needed only when a run is actually executed; keeping it
        # lazy makes lightweight CLI commands usable in minimal environments.
        import networkx as nx

        self.arguments = arguments
        self.graph = nx.DiGraph()
        self.paths = {}
        self.pathIndex = 0

    def store(self, index, accessList):
        """Record one instance's hashed access path."""
        # Paths are deduplicated by their basic-block sequence; node attributes
        # then record which access hashes were seen at each position in a path.
        path = [functionIndex for functionIndex, _ in accessList]
        pathHash = sha256(str(path).encode()).hexdigest()
        pathIndex = self.pathIndex

        if pathHash in self.paths:
            pathIndex = self.paths[pathHash][0]
            self.paths[pathHash][2].append(index)
        else:
            self.paths[pathHash] = (self.pathIndex, path, [index])
            self.pathIndex += 1

        counter = 0
        for functionIndex, hash in accessList:
            node = None

            if functionIndex not in self.graph:
                self.graph.add_node(functionIndex)

            node = self.graph.nodes[functionIndex]

            if pathIndex not in node:
                node[pathIndex] = {}

            if counter not in node[pathIndex]:
                node[pathIndex][counter] = set()

            if hash not in node[pathIndex][counter]:
                node[pathIndex][counter].add(hash)

            counter += 1


    def save(self, filename):
        """Write the graph and path manifest for one cache level."""
        import networkx as nx

        # GEXF attributes must be scalar-ish, so serialize nested sets/dicts at
        # the boundary instead of constraining the in-memory representation.
        for nodeNum in self.graph.nodes():
            node = self.graph.nodes[nodeNum]
            for pathIndex in node:
                node[pathIndex] = str(node[pathIndex])

        nx.write_gexf(self.graph, common.FILE_PATH(self.arguments.UUID, filename))

        with open(common.FILE_PATH(self.arguments.UUID, filename) + "_path.txt", 'w') as pathFile:
            for _, value in self.paths.items():
                value[2].sort()
                pathFile.write(str(value))
                pathFile.write('\n')
