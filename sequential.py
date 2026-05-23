"""
Simple sequential LangGraph workflow: height + weight -> BMI -> category -> answer text.
Requires: pip install langgraph
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from dotenv import load_dotenv

load_dotenv()

class BMIState(TypedDict, total=False):
    """Graph state: inputs flow through nodes; each node returns partial updates."""

    height_cm: float
    weight_kg: float
    height_m: float
    bmi: float
    category: str
    answer: str


def prepare_height_m(state: BMIState) -> dict:
    h_cm = state["height_cm"]
    w_kg = state["weight_kg"]
    if h_cm <= 0 or w_kg <= 0:
        raise ValueError("height_cm and weight_kg must be positive numbers")
    return {"height_m": h_cm / 100.0}


def compute_bmi(state: BMIState) -> dict:
    m = state["height_m"]
    bmi = state["weight_kg"] / (m * m)
    return {"bmi": round(bmi, 2)}


def classify_bmi(state: BMIState) -> dict:
    b = state["bmi"]
    if b < 18.5:
        category = "Underweight"
    elif b < 25:
        category = "Normal weight"
    elif b < 30:
        category = "Overweight"
    else:
        category = "Obese"
    return {"category": category}


def answer_question(state: BMIState) -> dict:
    text = (
        f"With height {state['height_cm']} cm and weight {state['weight_kg']} kg, "
        f"your BMI is {state['bmi']}, which falls in the \"{state['category']}\" range "
        f"(common adult cutoffs: under 18.5 underweight, 18.5–24.9 normal, "
        f"25–29.9 overweight, 30+ obese). "
        f"BMI = weight (kg) / height (m)²."
    )
    return {"answer": text}


def build_bmi_graph():
    g = StateGraph(BMIState)
    g.add_node("prepare_height_m", prepare_height_m)
    g.add_node("compute_bmi", compute_bmi)
    g.add_node("classify_bmi", classify_bmi)
    g.add_node("answer_question", answer_question)

    g.add_edge(START, "prepare_height_m")
    g.add_edge("prepare_height_m", "compute_bmi")
    g.add_edge("compute_bmi", "classify_bmi")
    g.add_edge("classify_bmi", "answer_question")
    g.add_edge("answer_question", END)

    workflow = g.compile()
    # print(workflow.get_graph().draw_mermaid_png())
    return workflow


if __name__ == "__main__":
    app = build_bmi_graph()
    out = app.invoke({"height_cm": 178.0, "weight_kg": 64.0})
    print(out["answer"])
