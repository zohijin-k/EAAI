from typing import Any, Dict, List


def build_strategy_prompt(context: Dict[str, Any]) -> str:
    company_profile = context.get("company_profile", {})
    recommended_country = context.get("recommended_country", "")
    country_scores = context.get("country_scores", [])
    risk_summary = context.get("risk_summary", [])
    required_certifications = context.get("required_certifications", [])
    roadmap = context.get("roadmap", [])

    score_lines = _format_country_scores(country_scores)
    risk_lines = _format_risk_summary(risk_summary)
    roadmap_lines = _format_roadmap(roadmap)

    return """
You are an export strategy AI assistant for Korean SMEs.

Generate a concise, executive-style export analysis summary.

Company Profile:
- Industry: {industry}
- Product: {product}
- Region: {region}
- Company Size: {company_size}
- Export Experience: {export_experience}
- Company Readiness Score: {readiness}
- Export Stage: {export_stage}
- Strengths: {strengths}
- Weaknesses: {weaknesses}
- Suggested Preparation: {suggested_preparation}

Recommended Country:
- {recommended_country}

Country Scores:
{score_lines}

Risk Summary:
{risk_lines}

Required Certifications / Regulations:
- {required_certifications}

Roadmap Requirements:
{roadmap_lines}

Write a natural Korean summary that explains why the recommended country is attractive,
what the company should prepare first, and how risk and certification issues affect execution.
""".strip().format(
        industry=company_profile.get("industry", ""),
        product=company_profile.get("product", ""),
        region=company_profile.get("region", ""),
        company_size=company_profile.get("company_size", ""),
        export_experience=company_profile.get("export_experience", ""),
        readiness=company_profile.get("company_readiness_score", ""),
        export_stage=company_profile.get("export_stage", ""),
        strengths=", ".join(company_profile.get("strengths", [])),
        weaknesses=", ".join(company_profile.get("weaknesses", [])),
        suggested_preparation=", ".join(company_profile.get("suggested_preparation", [])),
        recommended_country=recommended_country,
        score_lines=score_lines,
        risk_lines=risk_lines,
        required_certifications=", ".join(required_certifications),
        roadmap_lines=roadmap_lines,
    )


def _format_country_scores(country_scores: List[Dict[str, Any]]) -> str:
    if not country_scores:
        return "- No country scores available"

    lines = []
    for item in country_scores:
        lines.append(
            "- {country}: suitability={score}, market_size={market_size}, growth={growth}, "
            "competition={competition}, export_fit={export_fit}, reason={reason}".format(
                country=item.get("country", ""),
                score=item.get("export_suitability_score", ""),
                market_size=item.get("market_size", ""),
                growth=item.get("growth_potential", ""),
                competition=item.get("competition_intensity", ""),
                export_fit=item.get("export_fit", ""),
                reason=item.get("score_reason", ""),
            )
        )
    return "\n".join(lines)


def _format_risk_summary(risk_summary: List[Dict[str, Any]]) -> str:
    if not risk_summary:
        return "- No risk summary available"

    lines = []
    for item in risk_summary:
        lines.append(
            "- {country}: overall={overall}, exchange={exchange}, payment={payment}, "
            "logistics={logistics}, regulatory={regulatory}, summary={summary}".format(
                country=item.get("country", ""),
                overall=item.get("overall_risk", ""),
                exchange=item.get("exchange_risk", ""),
                payment=item.get("payment_risk", ""),
                logistics=item.get("logistics_risk", ""),
                regulatory=item.get("regulatory_risk", ""),
                summary=item.get("summary", ""),
            )
        )
    return "\n".join(lines)


def _format_roadmap(roadmap: List[Dict[str, Any]]) -> str:
    if not roadmap:
        return "- No roadmap available"

    lines = []
    for item in roadmap:
        lines.append(
            "- {phase}: action={action}, expected_output={expected_output}".format(
                phase=item.get("phase", ""),
                action=item.get("action", ""),
                expected_output=item.get("expected_output", ""),
            )
        )
    return "\n".join(lines)
