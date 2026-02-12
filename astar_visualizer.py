# astar_visualizer.py
"""
Visualization helper for A* scheduling.
Provides SearchNode, VisualSearchLogger and grid/graph generators.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional
from graphviz import Digraph
import html

class SearchNode:
    def __init__(self, event_request: Dict, g_cost: int, h_cost: int, soft_penalty: int):
        self.event = event_request
        self.g_cost = g_cost
        self.h_cost = h_cost
        self.soft_penalty = soft_penalty
        self.f_cost = g_cost + h_cost + soft_penalty
        self.state = "unexplored"  # unexplored, open, expanding, closed, conflict, selected
        self.parent: Optional['SearchNode'] = None

    def get_grid_key(self) -> str:
        venue = self.event.get('venue', 'Unknown')
        t = self.event.get('start').strftime('%H:%M')
        return f"{venue}_{t}"

class AStarVisualizationState:
    def __init__(self):
        self.steps: List[Dict] = []
        self.open_list: List[SearchNode] = []
        self.closed_list: List[SearchNode] = []
        self.current_node: Optional[SearchNode] = None
        self.final_solution: Optional[SearchNode] = None
        self.all_nodes: Dict[str, SearchNode] = {}

class VisualSearchLogger:
    def __init__(self):
        self.viz_state = AStarVisualizationState()
        self.enabled = False

    def enable(self):
        self.enabled = True
        self.viz_state = AStarVisualizationState()

    def disable(self):
        self.enabled = False

    def _record_step(self, action: str, node: Optional[SearchNode], message: str = ""):
        if not self.enabled:
            return
        step = {
            "step_number": len(self.viz_state.steps) + 1,
            "timestamp": datetime.now(),
            "action": action,
            "node": node,
            "f_cost": node.f_cost if node else None,
            "g_cost": node.g_cost if node else None,
            "h_cost": node.h_cost if node else None,
            "message": message
        }
        self.viz_state.steps.append(step)

    def log_node_added_to_open(self, node: SearchNode):
        node.state = "open"
        self.viz_state.open_list.append(node)
        self.viz_state.all_nodes[node.get_grid_key()] = node
        self._record_step("ADD_OPEN", node, f"Added {node.event['venue']} {node.event['start'].strftime('%H:%M')} to OPEN (f={node.f_cost})")

    def log_node_expansion(self, node: SearchNode):
        node.state = "expanding"
        self.viz_state.current_node = node
        self.viz_state.all_nodes[node.get_grid_key()] = node
        self._record_step("EXPAND", node, f"Expanding {node.event['venue']} {node.event['start'].strftime('%H:%M')} (f={node.f_cost})")

    def log_node_moved_to_closed(self, node: SearchNode):
        node.state = "closed"
        # remove from open if present
        if node in self.viz_state.open_list:
            try:
                self.viz_state.open_list.remove(node)
            except ValueError:
                pass
        self.viz_state.closed_list.append(node)
        self.viz_state.all_nodes[node.get_grid_key()] = node
        self._record_step("CLOSE", node, f"Moved to CLOSED: {node.event['venue']} {node.event['start'].strftime('%H:%M')}")

    def log_conflict_detected(self, node: SearchNode, conflicts: List[str]):
        node.state = "conflict"
        self.viz_state.all_nodes[node.get_grid_key()] = node
        self._record_step("CONFLICT", node, f"Conflict: {'; '.join(conflicts[:2])}")

    def log_solution_found(self, node: SearchNode):
        node.state = "selected"
        self.viz_state.final_solution = node
        self.viz_state.all_nodes[node.get_grid_key()] = node
        self._record_step("SOLUTION", node, f"Solution found: {node.event['venue']} {node.event['start'].strftime('%H:%M')} (f={node.f_cost})")

    def get_visualization_data(self):
        return {
            "steps": self.viz_state.steps,
            "open_list": self.viz_state.open_list,
            "closed_list": self.viz_state.closed_list,
            "current_node": self.viz_state.current_node,
            "final_solution": self.viz_state.final_solution,
            "all_nodes": self.viz_state.all_nodes
        }

# Grid and HTML helpers
def generate_time_slots(start_hour: int = 9, end_hour: int = 17, interval_minutes: int = 30):
    from datetime import datetime, time, timedelta
    today = datetime.now().date()
    current = datetime.combine(today, time(start_hour,0))
    end = datetime.combine(today, time(end_hour,0))
    slots = []
    while current < end:
        slots.append(current.strftime('%H:%M'))
        current += timedelta(minutes=interval_minutes)
    return slots

def get_color_for_state(state: str) -> str:
    color_map = {
        'unexplored': '#F0F0F0',
        'conflict': '#FF6B6B',
        'open': '#4ECDC4',
        'expanding': '#9B59B6',
        'closed': '#FFD93D',
        'selected': '#6BCF7F'
    }
    return color_map.get(state, '#F0F0F0')

def get_state_emoji(state: str) -> str:
    emoji_map = {
        'unexplored': '⬜',
        'conflict': '🔴',
        'open': '🔵',
        'expanding': '🟣',
        'closed': '🟡',
        'selected': '🟢'
    }
    return emoji_map.get(state, '⬜')

def format_cost_display(node: Optional[SearchNode]) -> str:
    if not node:
        return ""
    return f"f={node.f_cost} (g={node.g_cost}, h={node.h_cost}, soft={node.soft_penalty})"

def generate_html_grid(venues: List[str], time_slots: List[str], viz_state: AStarVisualizationState, show_costs: bool = False) -> str:
    html_parts = []
    html_parts.append("<style>table.grid{border-collapse:collapse;width:100%} td,th{border:1px solid #ddd;padding:6px;text-align:center;font-family:monospace;} .venue{background:#2c3e50;color:white;font-weight:bold;min-width:140px}</style>")
    html_parts.append("<table class='grid'>")
    # header
    html_parts.append("<tr><th class='venue'>Venue / Time</th>")
    for t in time_slots:
        html_parts.append(f"<th>{t}</th>")
    html_parts.append("</tr>")
    for v in venues:
        html_parts.append(f"<tr><td class='venue'>{v}</td>")
        for t in time_slots:
            key = f"{v}_{t}"
            node = viz_state.all_nodes.get(key)
            state = node.state if node else "unexplored"
            color = get_color_for_state(state)
            emoji = get_state_emoji(state)
            cost_html = f"<div style='font-size:10px'>{html.escape(format_cost_display(node))}</div>" if show_costs and node else ""
            html_parts.append(f"<td style='background:{color};min-width:70px;vertical-align:middle'>{emoji}{cost_html}</td>")
        html_parts.append("</tr>")
    html_parts.append("</table>")
    return "".join(html_parts)

def generate_legend_html() -> str:
    return """
    <div style="margin:10px 0;padding:10px;border-radius:6px;background:#f1f1f1">
      <b>Legend:</b> ⬜ Unexplored &nbsp;&nbsp; 🔴 Conflict &nbsp;&nbsp; 🔵 Open &nbsp;&nbsp; 🟣 Expanding &nbsp;&nbsp; 🟡 Closed &nbsp;&nbsp; 🟢 Selected
    </div>
    """

def create_step_summary(step: Dict) -> str:
    action = step.get('action','')
    msg = step.get('message','')
    f = step.get('f_cost')
    g = step.get('g_cost')
    h = step.get('h_cost')
    s = f"Step {step['step_number']}: {action} - {msg}"
    if f is not None:
        s += f" | f={f} (g={g}, h={h})"
    return s

def get_search_statistics(viz_data: Dict) -> Dict:
    steps = viz_data.get('steps',[])
    closed = viz_data.get('closed_list',[])
    open_list = viz_data.get('open_list',[])
    conflicts = [s for s in steps if s['action']=='CONFLICT']
    final = viz_data.get('final_solution')
    return {
        'total_steps': len(steps),
        'nodes_explored': len(closed),
        'nodes_in_open': len(open_list),
        'conflicts_found': len(conflicts),
        'solution_cost': final.f_cost if final else 0
    }

# Graphviz sequence diagram generator
def _node_label_for_graph(node: SearchNode) -> str:
    ev = node.event
    start = ev['start'].strftime('%Y-%m-%d %H:%M')
    end = ev['end'].strftime('%H:%M')
    venue = ev.get('venue', 'Unknown')
    f = node.f_cost
    g = node.g_cost
    h = node.h_cost
    # escape content
    return f"<b>{html.escape(venue)}</b><br/>{html.escape(start)} → {html.escape(end)}<br/>f={f}, g={g}, h={h}"

def generate_sequence_dot(viz_state: AStarVisualizationState, highlight_node: Optional[SearchNode] = None) -> str:
    dot = Digraph(format='svg')
    dot.attr(rankdir='LR')
    dot.attr('node', shape='rectangle', style='filled,rounded', fontname='Helvetica', fontsize='10')
    node_map = {}
    # Build nodes in order of steps (unique by grid key)
    counter = 1
    last_key = None
    for step in viz_state.steps:
        node = step.get('node')
        if not isinstance(node, SearchNode):
            continue
        key = node.get_grid_key()
        if key in node_map:
            nid = node_map[key]
        else:
            nid = f"n{counter}"
            node_map[key] = nid
            label = _node_label_for_graph(node)
            color = get_color_for_state(node.state)
            if highlight_node is not None and node is highlight_node:
                dot.node(nid, f"<{label}>", fillcolor=color, color="#0B6623", penwidth="2")
            else:
                dot.node(nid, f"<{label}>", fillcolor=color)
            counter += 1
        if last_key:
            dot.edge(node_map[last_key], node_map[key], penwidth="1.5")
        last_key = key
    return dot.source
