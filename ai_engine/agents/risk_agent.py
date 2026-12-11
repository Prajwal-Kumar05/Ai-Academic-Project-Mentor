import logging
from ai_engine.agents.common import generate_structured
from ai_engine.agents.heuristic_fallback import fallback_risks
from ai_engine.schemas import RiskResult

logger = logging.getLogger(__name__)


def assess_risks(
    project_idea: str,
    feasibility: dict,
    scope: dict,
    technology: dict,
    planning: dict,
) -> RiskResult:
    prompt = f"""Act as a senior academic project risk analyst and technical reviewer.
Identify 4 to 6 specific, domain-grounded execution risks for this academic project and provide realistic likelihood, impact, actionable mitigation, and a concrete contingency plan.

CRITICAL RISK ANALYSIS DIRECTIVES:
- Ground every risk in the project's actual domain, dataset/hardware needs, recommended technology stack, and weekly timeline.
- Cover key risk dimensions where applicable: data availability/quality, model/algorithm performance, hardware/API/integration latency, schedule/milestone slippage, and academic evaluation/scope creep.
- Avoid generic filler risks; reference specific components, datasets, protocols, or milestones from the context.
- Calibrate likelihood and impact strictly to "Low", "Medium", or "High".
- Return JSON only matching this exact schema: {RiskResult.model_json_schema()}

Idea: {project_idea.strip()}
Feasibility: {feasibility}
Scope: {scope}
Technology: {technology}
Planning: {planning}"""

    try:
        return generate_structured(prompt, RiskResult)
    except Exception as exc:
        logger.warning(f"Risk agent live LLM call unavailable ({exc}); using domain-aware fallback.")
        return fallback_risks(project_idea, feasibility, scope, technology, planning)
