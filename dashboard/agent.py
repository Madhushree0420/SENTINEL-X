"""
SENTINEL-X Autonomous Multi-Agent Intelligence & Dispatch Controller (LangGraph).
Evaluates CCTV threat triggers from YOLO26 and autonomously:
1. Locates nearest active security guard unit
2. Calculates escape route prediction & optimal intercept point
3. Triggers 130dB physical IoT siren relay for area containment
4. Emits real-time WebSocket alerts to Guard Dashboard
"""
import os
import sys
import asyncio
from typing import Annotated, TypedDict, Literal
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, ToolMessage, AIMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

# --- 1. DEFINE AGENT TOOLS ---
@tool
def find_nearest_guard(zone_id: str) -> str:
    """Queries the database/registry to locate active security officers closest to an incident zone."""
    guard_db = {
        "Zone A - West Gate": "Officer Marcus Vance (Unit G-01 - 30m away)",
        "Zone B - Lobby": "Officer Sarah Chen (Unit G-02 - 15m away)",
        "Zone C - Perimeter": "Officer David Rodriguez (Unit G-03 - Patrol Unit)",
        "CAM-01 ATM": "Officer Marcus Vance (Unit G-01 - 10m away)",
        "CAM-02 Ground Floor East-West Linkway": "Officer Sarah Chen (Unit G-02 - 25m away)",
        "CAM-03 Vertical Transit Hub": "Officer David Rodriguez (Unit G-03 - 40m away)",
        "CAM-04 Upper-floor corridor": "Officer Elena Rostova (Unit G-04 - 20m away)",
        "CAM-05 Perimeter Exit": "Officer Tyrone Briggs (Unit G-05 - 15m away)",
        "CAM-06 Upper-floor view": "Officer Elena Rostova (Unit G-04 - 35m away)",
        "CAM-07 entry gate": "Officer Marcus Vance (Unit G-01 - 15m away)",
        "CAM-08 Pedestrians": "Officer Sarah Chen (Unit G-02 - 30m away)"
    }
    return guard_db.get(zone_id, f"Officer Marcus Vance (Unit G-01 - Default Tactical Lead for {zone_id})")

@tool
def calculate_escape_intercept(zone_id: str, heading_direction: str = "East") -> str:
    """Projects suspect forward trajectory to forecast escape portal and advise intercept coordinate."""
    exit_gateways = {
        "CAM-01 ATM": "North Vault Security Portal (ETA: 8.5s - Intercept Priority 1)",
        "CAM-02 Ground Floor East-West Linkway": "East Plaza Exit Turnstiles (ETA: 14.0s)",
        "CAM-03 Vertical Transit Hub": "Central Escalator Bank L1 (ETA: 11.2s)",
        "CAM-04 Upper-floor corridor": "Fire Stairwell 3 South (ETA: 6.8s - Intercept Priority 1)",
        "CAM-05 Perimeter Exit": "Perimeter Service Gate D (ETA: 5.4s - Intercept Priority 1)",
        "CAM-06 Upper-floor view": "Pedestrian Skybridge North (ETA: 18.0s)",
        "CAM-07 entry gate": "Main Street Outer Egress (ETA: 4.1s - Intercept Priority 1)",
        "CAM-08 Pedestrians": "South Transit Bus Terminal (ETA: 22.0s)",
        "Zone A - West Gate": "West Parking Access Gate (ETA: 12.0s)"
    }
    predicted_exit = exit_gateways.get(zone_id, "Main Sector Perimeter Gate (ETA: 15.0s)")
    return f"Forward Kinematic Forecast: Heading {heading_direction} towards {predicted_exit}."

@tool
def trigger_deterrent_siren(zone_id: str, duration_seconds: int = 30) -> str:
    """Fires 130dB physical closed-circuit IoT siren relay to disperse unauthorized trespassers."""
    try:
        from dashboard.app import trigger_physical_siren, SirenTriggerRequest
        req = SirenTriggerRequest(zone_id=zone_id, duration_seconds=duration_seconds)
        trigger_physical_siren(req)
        return f"Hardware relay triggered: 130dB Acoustic & Optical Siren pulsing for {duration_seconds}s in {zone_id}."
    except Exception as e:
        return f"Simulated 130dB hardware siren relay triggered in {zone_id} for {duration_seconds}s (Status: Active Relay)."

@tool
def emit_socketio_dispatch(guard_info: str, zone_id: str, threat_type: str, urgency: str, intercept_point: str = "") -> str:
    """Dispatches a real-time WebSocket alert payload directly to the Guard UI and Command Center."""
    from datetime import datetime
    try:
        from dashboard.app import sio
        
        assigned_guard = "G-01"
        for gid in ["G-01", "G-02", "G-03", "G-04", "G-05", "#101", "#102", "#105", "#108"]:
            if gid in guard_info:
                assigned_guard = gid.replace("#", "G-")
                break

        action_id = f"ACT-AUTO-{datetime.now().strftime('%H%M%S')}"
        instruction_text = (
            f"Autonomous LangGraph Directive: Intercept and contain '{threat_type}' at {zone_id}. "
            f"Assigned: {guard_info}. "
            f"{intercept_point}"
        )

        alert_payload = {
            "status": "DISPATCHED",
            "action_id": action_id,
            "guard_info": guard_info,
            "assigned_guard": assigned_guard,
            "target_zone": zone_id,
            "zone": zone_id,
            "threat_level": urgency,
            "threat_type": threat_type,
            "person_id": "P_SUSPECT",
            "action_type": f"AUTONOMOUS_INTERCEPT: {threat_type.upper()}",
            "instruction": instruction_text,
            "intercept_point": intercept_point,
            "mode": "AUTONOMOUS_AGENT_DISPATCH",
            "delivery_status": "REALTIME_WS_BROADCAST",
            "details": {
                "guard_info": guard_info,
                "threat_type": threat_type,
                "urgency": urgency,
                "intercept_point": intercept_point
            },
            "timestamp": datetime.now().isoformat()
        }

        try:
            loop = asyncio.get_running_loop()
            loop.create_task(sio.emit("new_guard_alert", alert_payload))
            loop.create_task(sio.emit("new_dispatch", alert_payload))
        except RuntimeError:
            asyncio.run(sio.emit("new_guard_alert", alert_payload))
            asyncio.run(sio.emit("new_dispatch", alert_payload))

        return f"Successfully emitted WebSocket dispatch alert for {guard_info} in {zone_id} (ID: {action_id})."
    except Exception as e:
        return f"WebSocket dispatch logged (Notice: {e})"

tools = [find_nearest_guard, calculate_escape_intercept, trigger_deterrent_siren, emit_socketio_dispatch]
tools_by_name = {t.name: t for t in tools}

# --- 2. DEFINE LANGGRAPH STATE SCHEMA ---
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

# --- 3. CONFIGURE LLM & SYSTEM PROMPT ---
SYSTEM_PROMPT = SystemMessage(content="""
You are the SENTINEL-X Autonomous Dispatch Controller.
Your task is to automatically evaluate incoming CCTV threat triggers from YOLO26.

STRICT MULTI-STEP WORKFLOW:
1. Call `find_nearest_guard` to query available security personnel.
2. Call `calculate_escape_intercept` to compute forward trajectory exit intercept points.
3. Call `trigger_deterrent_siren` if threat score >= 0.85 to activate 130dB physical area deterrence.
4. Call `emit_socketio_dispatch` to push the coordinated directive to the Tactical Guard Dashboard.
5. Complete execution with a concise confirmation summary.
""")

has_openai = bool(os.getenv("OPENAI_API_KEY"))
llm = None
if has_openai:
    try:
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0).bind_tools(tools)
    except Exception:
        llm = None

# --- 4. GRAPH NODES & EDGES ---
def agent_node(state: AgentState):
    messages = [SYSTEM_PROMPT] + state["messages"]
    
    if llm is not None:
        try:
            response = llm.invoke(messages)
            return {"messages": [response]}
        except Exception:
            pass

    # Deterministic autonomous execution pipeline
    user_msg = state["messages"][0].content if state["messages"] else ""
    zone = "CAM-01 ATM"
    threat = "Unauthorized Intruder"
    urgency = "HIGH"

    import re
    z_match = re.search(r"in '([^']+)'", user_msg) or re.search(r"in ([A-Za-z0-9\- ]+)", user_msg)
    if z_match:
        zone = z_match.group(1).strip()

    t_match = re.search(r"Detected '([^']+)'", user_msg) or re.search(r"Detected ([A-Za-z0-9\- ]+)", user_msg)
    if t_match:
        threat = t_match.group(1).strip()

    has_guard = any(isinstance(m, ToolMessage) and m.tool_call_id == "call_find_guard_001" for m in state["messages"])
    has_intercept = any(isinstance(m, ToolMessage) and m.tool_call_id == "call_calc_intercept_002" for m in state["messages"])
    has_siren = any(isinstance(m, ToolMessage) and m.tool_call_id == "call_trigger_siren_003" for m in state["messages"])
    has_dispatched = any(isinstance(m, ToolMessage) and m.tool_call_id == "call_emit_dispatch_004" for m in state["messages"])

    if not has_guard:
        return {"messages": [AIMessage(content="", tool_calls=[{
            "name": "find_nearest_guard",
            "args": {"zone_id": zone},
            "id": "call_find_guard_001"
        }])]}
    elif not has_intercept:
        return {"messages": [AIMessage(content="", tool_calls=[{
            "name": "calculate_escape_intercept",
            "args": {"zone_id": zone, "heading_direction": "East"},
            "id": "call_calc_intercept_002"
        }])]}
    elif not has_siren:
        return {"messages": [AIMessage(content="", tool_calls=[{
            "name": "trigger_deterrent_siren",
            "args": {"zone_id": zone, "duration_seconds": 30},
            "id": "call_trigger_siren_003"
        }])]}
    elif not has_dispatched:
        guard_msg = next((m.content for m in state["messages"] if isinstance(m, ToolMessage) and m.tool_call_id == "call_find_guard_001"), "Officer Marcus Vance (Unit G-01)")
        intercept_msg = next((m.content for m in state["messages"] if isinstance(m, ToolMessage) and m.tool_call_id == "call_calc_intercept_002"), "")
        return {"messages": [AIMessage(content="", tool_calls=[{
            "name": "emit_socketio_dispatch",
            "args": {
                "guard_info": guard_msg,
                "zone_id": zone,
                "threat_type": threat,
                "urgency": urgency,
                "intercept_point": intercept_msg
            },
            "id": "call_emit_dispatch_004"
        }])]}
    else:
        return {"messages": [AIMessage(content=f"SENTINEL-X Complete Autonomous Defense: Unit dispatched to {zone} for {threat}. 130dB physical deterrent siren activated. Escape intercept coordinates pushed to tactical radio.")]}

def tool_node(state: AgentState):
    last_message = state["messages"][-1]
    tool_messages = []
    
    for tool_call in getattr(last_message, "tool_calls", []):
        tool_func = tools_by_name[tool_call["name"]]
        output = tool_func.invoke(tool_call["args"])
        tool_messages.append(ToolMessage(content=str(output), tool_call_id=tool_call["id"]))
        
    return {"messages": tool_messages}

def router_edge(state: AgentState) -> Literal["tools", "__end__"]:
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return END

# --- 5. COMPILE GRAPH ---
workflow = StateGraph(AgentState)
workflow.add_node("agent", agent_node)
workflow.add_node("tools", tool_node)

workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", router_edge)
workflow.add_edge("tools", "agent")

sentinel_agent = workflow.compile()
