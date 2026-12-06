from pathlib import Path

from gbnf_experiment.make_agent import make_agent


def describe_make_agent():
    def it_caps_each_pi_bash_call_at_claude_codes_ten_minute_ceiling(tmp_path: Path):
        (tmp_path / "models.json").write_text('{"providers": {"rcllm": {}}}')
        agent = make_agent(model="glm-5.3-flash", effort="low", auth="subscription", pi_home=tmp_path)
        assert agent.tool_timeout == 600
