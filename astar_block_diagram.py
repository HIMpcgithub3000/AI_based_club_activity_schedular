# astar_block_diagram.py
import graphviz

def generate_astar_diagram(path_nodes, diagram_title="A* Path Diagram"):
    """
    path_nodes = list of nodes in order:
        [
         {"id":"S1", "label":"Venue A\n10:00-12:00\nf=32 g=20 h=12"},
         {"id":"N2", "label":"Venue A\n10:30-12:30\nf=28 g=18 h=10"},
         {"id":"N3", "label":"Lab C\n11:00-13:00\nf=22 g=15 h=7"},
         {"id":"BEST", "label":"Hall B\n12:00-14:00\nf=15 g=8 h=7"},
        ]
    """

    dot = graphviz.Digraph(comment=diagram_title)
    dot.attr(rankdir='LR')  # left→right flow like Simulink

    # Style
    dot.attr('node',
             shape='box',
             style='filled',
             fontsize='12',
             fontname='Helvetica')

    # Create nodes
    for node in path_nodes:
        dot.node(node["id"], node["label"], fillcolor="#C9ECFF")

    # Create arrows between nodes (S1→N2→N3→BEST)
    for i in range(len(path_nodes) - 1):
        dot.edge(path_nodes[i]["id"], path_nodes[i+1]["id"],
                 arrowsize='0.7')

    return dot
