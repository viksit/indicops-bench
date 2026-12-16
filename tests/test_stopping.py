import json
import sys
from types import SimpleNamespace

import pytest

import eval as runner
from indicops_bench.stopping import resolve_stop_token_ids, verify_stop_policy


class Tokenizer:
    eos_token_id = 248046
    eos_token_ids = (248044,)

    def encode(self, text, add_special_tokens=False):
        assert not add_special_tokens
        return [ord(c) - 33 for c in text]

    def decode(self, tokens):
        return "".join(chr(i + 33) for i in tokens)

    def apply_chat_template(self, messages, **kwargs):
        assert kwargs == {
            "tokenize": False,
            "add_generation_prompt": True,
            "enable_thinking": False,
        }
        return messages[-1]["content"]


def test_qwen():
    tok = Tokenizer()
    gold = [runner.qualification_text(r) for _, r in runner.load_rows("v1_synthetic")]
    with pytest.raises(ValueError, match="0/200 survived"):
        verify_stop_policy(tok, [1, 12], gold[:200])
    assert verify_stop_policy(tok, resolve_stop_token_ids(tok), gold) == {
        "total": 400,
        "survived": 400,
    }


def test_native(tmp_path):
    (tmp_path / "generation_config.json").write_text('{"eos_token_id":[248046,248047]}')
    (tmp_path / "config.json").write_text('{"text_config":{"eos_token_id":248048}}')
    assert resolve_stop_token_ids(Tokenizer(), tmp_path) == [
        248044,
        248046,
        248047,
        248048,
    ]
    with pytest.raises(ValueError):
        resolve_stop_token_ids(object())


@pytest.mark.parametrize(
    "ids,texts",
    [([], ["x"]), ([1], []), ([1], ["abc", '"']), ([True], ["x"]), ([1], [""])],
)
def test_fail_closed(ids, texts):
    with pytest.raises(ValueError):
        verify_stop_policy(Tokenizer(), ids, texts)


def test_decode_mismatch():
    tok = Tokenizer()
    tok.decode = lambda ids: ""
    with pytest.raises(ValueError, match="decode mismatch"):
        verify_stop_policy(tok, [4], ["हिंदी"])


def test_mlx_gate_and_batch(monkeypatch, tmp_path):
    args = SimpleNamespace(
        backend="mlx",
        model=str(tmp_path),
        batch_size=2,
        max_tokens=512,
        no_thinking=True,
    )
    (tmp_path / "config.json").write_text("{}")
    config = tmp_path / "generation_config.json"
    config.write_text('{"eos_token_id":12}')
    calls = []

    def batch(model, tok, prompts, max_tokens, return_token_ids, **kwargs):
        assert tok.eos_token_ids == {248044, 248046, 248047}
        assert max_tokens == 512 and return_token_ids
        calls.append(len(prompts))
        return SimpleNamespace(
            texts=["{}"] * len(prompts), token_ids=[[5, 6]] * len(prompts)
        )

    monkeypatch.setitem(
        sys.modules,
        "mlx_lm",
        SimpleNamespace(
            load=lambda path, lazy: (None, Tokenizer()), batch_generate=batch
        ),
    )
    monkeypatch.setattr(runner, "version", lambda name: "mock")
    rows = runner.load_rows("v1_synthetic")[:3]
    with pytest.raises(ValueError, match="0/3"):
        list(runner.local_outputs(args, rows, {}))
    assert calls == []
    config.write_text('{"eos_token_id":248047}')
    meta = {}
    outputs = list(runner.local_outputs(args, rows, meta))
    assert calls == [2, 1] and meta["qualification"]["survived"] == 3
    assert len(outputs) == 3 and outputs[0]["generated_tokens"] == 2


def test_receipt(tmp_path, monkeypatch):
    out = tmp_path / "parser.json"
    monkeypatch.setattr(
        sys, "argv", ["eval.py", "--backend", "parser", "--out", str(out)]
    )
    runner.main()
    receipt = json.loads(out.read_text())
    assert len(receipt["results"]) == 400
    for key, stats in receipt["summary"].items():
        rows = [r for r in receipt["results"] if r["task"] == key.split("/")[-1]]
        assert stats["count"] == len(rows) == 200
        for mode in ("strict", "recovered"):
            assert sum(stats[mode]["reasons"].values()) == 200
            for metric, value in stats[mode].items():
                if metric not in {"reasons", "conditional_arithmetic"}:
                    assert sum(r["grade"][mode][metric] for r in rows) / 200 == value


@pytest.mark.parametrize("backend", ["openai", "anthropic"])
def test_provider_messages(monkeypatch, backend):
    args = SimpleNamespace(
        backend=backend, model="dummy", no_thinking=True, max_tokens=512
    )
    rows = runner.load_rows("v1_synthetic")[:1]
    messages = rows[0][1]["messages"]

    def create(**kwargs):
        if backend == "openai":
            assert (
                kwargs["input"] == messages and kwargs["reasoning"]["effort"] == "none"
            )
        else:
            assert (
                kwargs["system"] == messages[0]["content"]
                and kwargs["messages"] == messages[1:]
            )
            assert kwargs["thinking"]["type"] == "disabled"
        return SimpleNamespace(
            output_text="{}",
            content=[SimpleNamespace(type="text", text="{}")],
            usage=SimpleNamespace(output_tokens=2),
            stop_reason="end_turn",
            incomplete_details=None,
            status="completed",
            id="id",
            model="dummy",
        )

    client = SimpleNamespace(
        responses=SimpleNamespace(create=create),
        messages=SimpleNamespace(create=create),
    )
    monkeypatch.setitem(
        sys.modules,
        backend,
        SimpleNamespace(OpenAI=lambda: client, Anthropic=lambda: client),
    )
    monkeypatch.setattr(runner, "version", lambda name: "mock")
    answer = next(runner.outputs(args, rows, {}))
    assert answer["raw"] == "{}" and answer["generated_tokens"] == 2


def test_missing_split(monkeypatch, tmp_path):
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    with pytest.raises(FileNotFoundError):
        runner.load_rows("natural60")


def test_bad_thinking_template():
    tok = Tokenizer()
    tok.apply_chat_template = lambda *a, **kw: "assistant\n<think>\n"
    with pytest.raises(ValueError, match="thinking enabled"):
        runner.render(tok, [], True)


def test_hf_native_eos(monkeypatch, tmp_path):
    (tmp_path / "config.json").write_text("{}")
    args = SimpleNamespace(
        backend="hf",
        model=str(tmp_path),
        batch_size=1,
        max_tokens=512,
        no_thinking=True,
    )

    class Stub:
        device = "cpu"

        def generate(self, **kwargs):
            assert kwargs["eos_token_id"] == [248044, 248046]
            assert not kwargs["do_sample"]
            return self

        def __getitem__(self, key):
            return SimpleNamespace(tolist=lambda: [90, 92, 248046])

    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(
            AutoTokenizer=SimpleNamespace(from_pretrained=lambda path: Tokenizer()),
            AutoModelForCausalLM=SimpleNamespace(
                from_pretrained=lambda path, **kw: Stub()
            ),
        ),
    )
    monkeypatch.setitem(
        sys.modules,
        "torch",
        SimpleNamespace(tensor=lambda x, device: x, ones_like=lambda x: x),
    )
    monkeypatch.setattr(runner, "version", lambda name: "mock")
    answer = next(runner.outputs(args, runner.load_rows("v1_synthetic")[:1], {}))
    assert answer["raw"] == "{}" and answer["finish_reason"] == "stop"
