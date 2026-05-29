"""
Topological sorting for system dependency-based troubleshooting order.

This module implements Kahn's algorithm for determining troubleshooting order
based on system dependencies. Systems with no upstream dependencies should
be checked first.
"""
from typing import Dict, List, Set, Tuple


class CircularDependencyError(Exception):
    """Raised when circular dependencies are detected in the topology."""
    def __init__(self, cycles: List[List[str]]):
        self.cycles = cycles
        super().__init__(f"Circular dependencies detected: {cycles}")


class TopologySorter:
    """
    Topological sorter using Kahn's algorithm for determining
    troubleshooting order based on system dependencies.

    Systems with no upstream dependencies (leaf nodes from a diagnostic
    perspective) should be checked first, as problems there won't cascade
    to other systems.
    """

    def __init__(self, graph: Dict[str, List[str]], in_degree: Dict[str, int]):
        """
        Initialize the topology sorter.

        Args:
            graph: Adjacency list where key=system, value=list of systems it depends on
            in_degree: Dictionary mapping system to its in-degree (number of dependencies)
        """
        self.graph: Dict[str, List[str]] = graph
        self.in_degree: Dict[str, int] = in_degree

    def sort(self, systems: List[str]) -> List[str]:
        """
        Sort systems by troubleshooting order using Kahn's algorithm.

        Systems with no upstream dependencies (leaf nodes in the dependency graph
        from a diagnostic perspective) are checked first.

        Args:
            systems: List of system names to sort

        Returns:
            List of systems in troubleshooting order (independent systems first)
        """
        if not systems:
            return []

        # Create working copies
        in_degree = dict(self.in_degree)
        graph = dict(self.graph)

        # Filter to only requested systems
        relevant_systems = set(s.upper() for s in systems)

        # Build queue of systems with no pending dependencies
        queue = []
        for sys in relevant_systems:
            if sys in in_degree and in_degree[sys] == 0:
                queue.append(sys)

        result = []
        while queue:
            # Get system with no pending dependencies
            current = queue.pop(0)
            result.append(current)

            # Reduce in-degree for dependent systems
            for dependent in graph.get(current, []):
                if dependent in relevant_systems:
                    in_degree[dependent] -= 1
                    if in_degree[dependent] == 0:
                        queue.append(dependent)

        # Add any systems not yet processed (likely circular dependencies)
        remaining = relevant_systems - set(result)
        result.extend(remaining)

        return result

    def detect_cycles(self) -> List[List[str]]:
        """
        Detect circular dependencies in the topology using DFS.

        Returns:
            List of cycles found (each cycle is a list of system names)
        """
        cycles = []
        visited: Set[str] = set()
        rec_stack: Set[str] = set()

        def dfs(node: str, path: List[str]) -> bool:
            visited.add(node)
            rec_stack.add(node)
            path.append(node)

            for neighbor in self.graph.get(node, []):
                if neighbor not in visited:
                    if dfs(neighbor, path):
                        return True
                elif neighbor in rec_stack:
                    # Found cycle
                    cycle_start = path.index(neighbor)
                    cycles.append(path[cycle_start:] + [neighbor])

            path.pop()
            rec_stack.remove(node)
            return False

        for node in self.graph:
            if node not in visited:
                dfs(node, [])

        return cycles

    def has_cycles(self) -> bool:
        """
        Check if there are any circular dependencies.

        Returns:
            True if circular dependencies exist
        """
        return len(self.detect_cycles()) > 0


def build_topology_graph(
    system_dependencies: Dict[str, List[str]]
) -> Tuple[Dict[str, List[str]], Dict[str, int]]:
    """
    Build adjacency list and in-degree map from system dependencies.

    Args:
        system_dependencies: Dict mapping system name to list of systems it depends on

    Returns:
        Tuple of (adjacency_list, in_degree_map)
        adjacency_list: graph[node] = list of systems that depend on node
        in_degree_map: number of systems that this system depends on
    """
    graph: Dict[str, List[str]] = {}
    in_degree: Dict[str, int] = {}

    # Initialize all nodes in the graph
    for name in system_dependencies:
        if name not in graph:
            graph[name] = []
        if name not in in_degree:
            in_degree[name] = 0
        # Also initialize all dependencies
        for dep in system_dependencies.get(name, []):
            if dep not in graph:
                graph[dep] = []
            if dep not in in_degree:
                in_degree[dep] = 0

    # Add UNKNOWN system for unknown dependencies
    graph['UNKNOWN'] = []
    in_degree['UNKNOWN'] = 0

    # Build edges: dependency -> dependent
    # If B depends on A, then edge is A -> B (A is depended upon by B)
    for name, deps in system_dependencies.items():
        for dep in deps:
            if dep in system_dependencies:
                graph[dep].append(name)  # dep -> name (dep is depended upon by name)
                in_degree[name] += 1

    return graph, in_degree


def sort_systems_by_dependency(
    systems: List[str],
    system_dependencies: Dict[str, List[str]]
) -> List[str]:
    """
    Sort systems by troubleshooting order.

    This is a convenience function that builds the topology graph
    and sorts in one call.

    Args:
        systems: List of system names to sort
        system_dependencies: Dict mapping system name to list of systems it depends on

    Returns:
        List of systems in troubleshooting order
    """
    if not systems:
        return []

    graph, in_degree = build_topology_graph(system_dependencies)
    sorter = TopologySorter(graph, in_degree)
    return sorter.sort(systems)


class SystemTopologySorter(TopologySorter):
    """
    TopologySorter specialized for hospital system dependencies.

    This class directly builds the dependency graph from SYSTEM_TOPOLOGY
    which is a Dict[str, SystemNode] structure.
    """

    def __init__(self, system_topology: Dict[str, object]):
        """
        Initialize from SYSTEM_TOPOLOGY dict.

        Args:
            system_topology: Dict mapping system name to SystemNode with depends_on attribute
        """
        # Convert SystemNode dict to dependency dict
        system_dependencies: Dict[str, List[str]] = {}
        for name, node in system_topology.items():
            # Handle both dict-like and object-like nodes
            if hasattr(node, 'depends_on'):
                system_dependencies[name] = node.depends_on
            elif isinstance(node, dict):
                system_dependencies[name] = node.get('depends_on', [])
            else:
                system_dependencies[name] = []

        graph, in_degree = build_topology_graph(system_dependencies)
        super().__init__(graph, in_degree)
