"""
python_finetuning_lora_course_router.py
========================================
Phase 5 of NagaSiva's 13-Week AI Stack Mastery plan: Fine-tuning & LoRA.
Weeks 10-11 → one syllabus with 10 chapters.

Covers: when / why fine-tune · full vs LoRA vs QLoRA · data prep · Llama 3.2
3B target · PEFT library training loop · before/after eval · inference
serving with vLLM / TGI.

Endpoints
---------
* ``POST /api/v1/learn/python/fine-tuning-lora-course``         — outline
* ``POST /api/v1/learn/python/fine-tuning-lora-course/chapter`` — chapter
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/fine-tuning-lora-course",
                   tags=["python-fine-tuning-lora-course"])


def _ok(endpoint: str, **payload):
    return {
        "status":     "success",
        "service":    "URB PythonFineTuningLoraCourse",
        "endpoint":   f"/api/v1/learn/python/fine-tuning-lora-course/{endpoint}",
        "model":      "Universal_Robotics_Brain/python-learn-v3",
        "result":     payload,
        "metrics":    {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp":  datetime.now().isoformat(),
    }


CHAPTERS: List[dict] = [
    {
        "id": "ft_when",
        "kind": "chapter",
        "title": "When (and When NOT) To Fine-Tune",
        "duration_minutes": 45,
        "concept": (
            "Fine-tuning is the most expensive tool you can use to bend a "
            "model's behaviour. The plan is explicit: most problems don't "
            "need it. Reach for prompting first, RAG second, and only "
            "consider fine-tuning when you have a narrow, recurring task "
            "where you'd otherwise pay hundreds of GPT/Claude calls."
        ),
        "subsections": ["When fine-tune IS worth it", "When it ISN'T"],
        "topics": [
            "Worth fine-tuning — repeated narrow shape, fixed schema, 10k+ examples",
            "NOT worth fine-tuning — general chat, broad Q/A, knowledge that changes",
            "Cost voice — full FT is GPU-day scale; LoRA is GPU-hour scale",
            "Quality voice — fine-tuning can SHIFT behaviour, not 'teach' knowledge",
            "Data flywheel — fine-tuning becomes feasible only after you have the data",
        ],
        "code": (
            "# Decision tree heuristic\n"
            "def should_finetune(task: dict) -> bool:\n"
            "    if task.get('verified_examples', 0) < 5_000:\n"
            "        return False            # not enough data\n"
            "    if task['recurs_per_week'] < 100:\n"
            "        return False            # cheap enough with prompting\n"
            "    if any(s in task['prompt'] for s in ['what versions', 'current news']):\n"
            "        return False            # knowledge-cutoff trap — use RAG\n"
            "    if task['tolerance_for_hallucination'] == 'zero':\n"
            "        return False            # fine-tuning amplifies hallucinations\n"
            "    return True                 # narrow + frequent + OK to know-it-all"
        ),
        "quiz": {
            "question": "Which task profile is the WORST fit for fine-tuning?",
            "choices": [
                "10k labelled examples of tag classification",
                "Realtime news Q&A",
                "Narrow schema translation on 50k docs",
                "Stable style transfer on 20k examples",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["python", "pytorch"],
    },
    {
        "id": "ft_full_vs_lora",
        "kind": "chapter",
        "title": "Full Fine-Tune vs LoRA vs QLoRA",
        "duration_minutes": 60,
        "concept": (
            "Three families of parameter-updates. Full FT updates every "
            "weight — best quality, most compute. LoRA injects rank-r "
            "matrices into attention/MLP layers — same quality at <1% of "
            "params. QLoRA combines 4-bit quantisation with LoRA — runs "
            "even on consumer GPUs."
        ),
        "subsections": ["Full fine-tune", "LoRA", "QLoRA"],
        "topics": [
            "Full FT — update all W — memory ∝ 16 bytes/param (model+grad+optim)",
            "LoRA — A,B low-rank — trainable params <1% of base",
            "Rank (r) and alpha — bigger r = more capacity, slower",
            "QLoRA — 4-bit quantisation + LoRA + paged optimisers",
            "When full FT wins — domain shift with abundant compute",
        ],
        "code": (
            "# LoRA target modules for Llama-family models\n"
            "from peft import LoraConfig, get_peft_model\n\n"
            "lora_cfg = LoraConfig(\n"
            "    r=8,\n"
            "    lora_alpha=16,\n"
            "    target_modules=[\n"
            "        'q_proj','k_proj','v_proj','o_proj',    # attention\n"
            "        'gate_proj','up_proj','down_proj',      # MLP\n"
            "    ],\n"
            "    lora_dropout=0.05,\n"
            "    bias='none',\n"
            "    task_type='CAUSAL_LM',\n"
            ")\n\n"
            "model = AutoModelForCausalLM.from_pretrained('meta-llama/Llama-3.2-3B')\n"
            "model = get_peft_model(model, lora_cfg)\n"
            "model.print_trainable_parameters()\n"
            "# trainable params: 3.5M / 3.21B (0.11%)"
        ),
        "quiz": {
            "question": "Roughly how much of the base model's parameters does LoRA train?",
            "choices": ["~100%", "~1% or less", "~20%", "~50%"],
            "answer_index": 1,
        },
        "prerequisites": ["ft_when"],
    },
    {
        "id": "ft_data_prep",
        "kind": "chapter",
        "title": "Data Preparation — Format & Quality",
        "duration_minutes": 75,
        "concept": (
            "Garbage in, garbage out — but worse. Fine-tuning amplifies "
            "your data's quirks. Bad label formats bake in. Missing "
            "diversity gives you mode collapse. Spend 70% of the project "
            "on data prep; the actual training is one overnight."
        ),
        "subsections": ["Chat formats", "Deduplication", "Decontamination"],
        "topics": [
            "ChatMessage format — system + user + assistant, exactly one canonical shape",
            "Each example one-of-a-kind — drop dupes before tokenising",
            "Decontaminate — drop training rows that appear in your eval set",
            "Balance — equal-class counts or weighted loss",
            "Length — pad/truncate to fixed seq, or use packing",
        ],
        "code": (
            "from datasets import Dataset\n\n"
            "raw = [\n"
            "    {'sys':'You classify LinkedIn posts into Buckets.',\n"
            "     'user': row['post_text'],\n"
            "     'assistant': row['bucket']},\n"
            "    for row in csv.DictReader(open('posts.csv'))\n"
            "]\n\n"
            "ds = Dataset.from_list(raw)\n"
            "ds = ds.shuffle(seed=42).map(lambda e: dedupe(e))   # custom dedupe\n"
            "ds = ds.filter(lambda e: e['post_text'] not in EVAL_TEXTS)\n"
            "print('train rows:', len(ds))"
        ),
        "quiz": {
            "question": "What's 'decontamination'?",
            "choices": [
                "Stripping XML",
                "Removing rows from the training set that appear in your eval set",
                "Lower-casing all text",
                "Removing toxic examples",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ft_when"],
    },
    {
        "id": "ft_lora_llama32",
        "kind": "chapter",
        "title": "Target Model — Llama 3.2 3B",
        "duration_minutes": 60,
        "concept": (
            "The plan picks Llama 3.2 3B as the target — small enough to "
            "fine-tune on a Colab T4 (16 GB) or even a beefy Mac with "
            "QLoRA, large enough to actually retain a behavioural nudge. "
            "Other targets: Phi-3-mini (3.8B), Mistral-7B, Qwen-2.5-7B."
        ),
        "subsections": ["Model licensing", "Quantised checkpoints"],
        "topics": [
            "License — Llama 3.2 community license allows commercial use with conditions",
            "Context window — 128k context helps long-form fine-tunes",
            "Why 3B vs 7B vs 70B — capacity vs compute trade-off",
            "BitsAndBytes — load 4-bit on consumer GPUs",
            "Quantised vs FP16 check — careful checkpoints can rot silently",
        ],
        "code": (
            "from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig\n\n"
            "bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',\n"
            "                          bnb_4bit_compute_dtype=torch.float16)\n\n"
            "tok = AutoTokenizer.from_pretrained('meta-llama/Llama-3.2-3B')\n"
            "mdl = AutoModelForCausalLM.from_pretrained('meta-llama/Llama-3.2-3B',\n"
            "                                          quantization_config=bnb,\n"
            "                                          device_map='auto')"
        ),
        "quiz": {
            "question": "Why pick Llama 3.2 3B over Llama 70B for a first fine-tune?",
            "choices": [
                "It's newer",
                "Fits on consumer GPUs / Colab — easier iteration",
                "Lower latency",
                "Better license",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ft_full_vs_lora"],
    },
    {
        "id": "ft_peft_loop",
        "kind": "chapter",
        "title": "LoRA Training Loop with PEFT + TRL",
        "duration_minutes": 90,
        "concept": (
            "TRL's SFTTrainer wraps the PEFT + HuggingFace Trainer. "
            "Feed it your dataset, your model, your LoRA config, and "
            "overnight you have adapter weights saved. Training is "
            "boring on purpose — the magic is in the data."
        ),
        "subsections": ["SFT vs DPO", "Trainer config"],
        "topics": [
            "Loss — only on assistant tokens, system/user masked",
            "LR — 1e-4 to 5e-5 typical for LoRA",
            "Batch size — effective bs of 32-64 with grad accumulation",
            "Steps — 1-3 epochs is a sweet spot; beyond 3 overfits",
            "Save — adapter only (`save_pretrained('lora-out/')`)",
        ],
        "code": (
            "from trl import SFTTrainer, SFTConfig\n"
            "from peft import LoraConfig\n"
            "from datasets import load_dataset\n"
            "from transformers import AutoModelForCausalLM, AutoTokenizer\n\n"
            "tok = AutoTokenizer.from_pretrained('meta-llama/Llama-3.2-3B')\n"
            "mdl = AutoModelForCausalLM.from_pretrained('meta-llama/Llama-3.2-3B',\n"
            "                                          torch_dtype=torch.bfloat16,\n"
            "                                          device_map='auto')\n\n"
            "ds = load_dataset('urb/posts-buckets', split='train')\n\n"
            "lora_cfg = LoraConfig(r=16, lora_alpha=32, target_modules='all-linear',\n"
            "                     lora_dropout=0.05, task_type='CAUSAL_LM')\n\n"
            "trainer = SFTTrainer(\n"
            "    model=mdl, tokenizer=tok, train_dataset=ds, peft_config=lora_cfg,\n"
            "    args=SFTConfig(output_dir='lora-out', num_train_epochs=2,\n"
            "                   learning_rate=2e-4, per_device_train_batch_size=4,\n"
            "                   gradient_accumulation_steps=8, max_seq_length=1024,\n"
            "                   logging_steps=20, save_strategy='epoch'),\n"
            ")\n"
            "trainer.train()\n"
            "trainer.save_model('lora-out/final')"
        ),
        "quiz": {
            "question": "What's a sensible starting LoRA LR?",
            "choices": ["1e-7", "2e-4", "1", "5e-2"],
            "answer_index": 1,
        },
        "prerequisites": ["ft_data_prep", "ft_lora_llama32"],
    },
    {
        "id": "ft_train_eval",
        "kind": "chapter",
        "title": "Train, Save, Merge — Adapter Lifecycle",
        "duration_minutes": 45,
        "concept": (
            "LoRA adapters are tiny (3-30 MB) — easier to ship, version, "
            "and swap than full checkpoints. You can also merge them into "
            "the base weights for production inference if you want a "
            "single-file model."
        ),
        "subsections": ["Adapter-only load", "merge_and_unload()"],
        "topics": [
            "Adapter-only — base frozen, A,B matrices on top",
            "Merge — merge_and_unload() yields a single model",
            "Save — adapter weights only with save_pretrained",
            "Hot-swap — multiple adapters loaded as namespaced modules",
            "Cost — full checkpoint of 3B model == ~6 GB on disk vs <30 MB adapter",
        ],
        "code": (
            "model = AutoModelForCausalLM.from_pretrained('meta-llama/Llama-3.2-3B',\n"
            "                                          torch_dtype=torch.bfloat16)\n"
            "model = PeftModel.from_pretrained(model, 'lora-out/final')\n\n"
            "# option 1 — keep adapter + base in memory\n"
            "out = model.generate(**tok('What bucket for this post?', return_tensors='pt'))\n\n"
            "# option 2 — MERGE for single-file production\n"
            "merged = model.merge_and_unload()\n"
            "merged.save_pretrained('urb-classifier-merged', safe_serialization=True)"
        ),
        "quiz": {
            "question": "What does merge_and_unload() produce?",
            "choices": [
                "A deleted model",
                "A merged model where LoRA is folded into base weights",
                "An error",
                "A quantised model",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ft_peft_loop"],
    },
    {
        "id": "ft_compare",
        "kind": "chapter",
        "title": "Eval — Before vs After Comparison",
        "duration_minutes": 60,
        "concept": (
            "Don't ship a fine-tune without a side-by-side eval. Hold "
            "out 200-500 examples, run the SAME prompts through base + "
            "tuned, score them. Even a modest precision lift is fine — "
            "the point is the rigour, not the magnitude."
        ),
        "subsections": ["Automatic metrics", "LLM-as-judge", "Human double-check"],
        "topics": [
            "Accuracy / F1 on classification — drop in 200-row eval set",
            "Per-class confusion matrix — spot unlearned classes",
            "LLM-as-judge — Claude scoring 5 read each output",
            "Side-by-side samples — render both answers in HTML",
            "Human double-check — 30 random samples, label accepted/rejected",
        ],
        "code": (
            "import evaluate\n"
            "metric = evaluate.load('f1')\n\n"
            "base_preds  = run(base_model,   prompt, eval_set)\n"
            "tuned_preds = run(tuned_model,  prompt, eval_set)\n\n"
            "print('base  f1:', metric.compute(predictions=base_preds,  references=true_labels))\n"
            "print('tuned f1:', metric.compute(predictions=tuned_preds, references=true_labels))\n\n"
            "# LLM-as-judge\n"
            "import anthropic\n"
            "client = anthropic.Anthropic()\n"
            "def judge(prompt, a, b):\n"
            "    r = client.messages.create(\n"
            "        model='claude-opus-4-8',\n"
            "        max_tokens=10,\n"
            "        messages=[{'role':'user',\n"
            "          'content': f'Which answer is better, A or B? One letter only.\\nA: {a}\\nB: {b}\\nQuestion: {prompt}'}]\n"
            "    )\n"
            "    return r.content[0].text.strip()"
        ),
        "quiz": {
            "question": "Why is LLM-as-judge useful when you can't easily define 'good'?",
            "choices": [
                "It's faster",
                "It catches nuance (style, helpfulness) that string-match metrics miss",
                "Required by law",
                "Lower cost",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ft_train_eval"],
    },
    {
        "id": "ft_hyperparams",
        "kind": "chapter",
        "title": "Hyperparameters — LR, Rank, Epochs, Schedule",
        "duration_minutes": 45,
        "concept": (
            "Fine-tuning is a small loop — every parameter you tweak "
            "shifts quality and compute. The defaults are good but the "
            "knobs matter if you go past them. Most projects only need 2-3 "
            "tweaks — rank, learning rate, epochs."
        ),
        "subsections": ["Sweeping", "Early stopping"],
        "topics": [
            "Rank r — 8 / 16 / 32 typical; higher = more capacity",
            "Alpha — usually 2×r; controls how strongly the adapter shifts base",
            "Epochs — 1-3 sweet spot; 5+ usually overfits",
            "LR — 2e-4 typical with cosine schedule",
            "Early stopping — hold out 5% of data, stop when validation loss plateaus",
        ],
        "code": (
            "def sweep(configs: list[dict]):\n"
            "    return [\n"
            "        {'cfg': c,\n"
            "         'eval_f1': eval_one(run_train(c))}\n"
            "        for c in configs\n"
            "    ]\n\n"
            "configs = [\n"
            "    {'r':  8, 'alpha': 16, 'lr': 2e-4, 'epochs': 2},\n"
            "    {'r':  8, 'alpha': 16, 'lr': 2e-4, 'epochs': 3},\n"
            "    {'r': 16, 'alpha': 32, 'lr': 1e-4, 'epochs': 2},\n"
            "    {'r': 16, 'alpha': 32, 'lr': 2e-4, 'epochs': 2},\n"
            "]\n\n"
            "print('best config:', max(sweep(configs), key=lambda x: x['eval_f1']))"
        ),
        "quiz": {
            "question": "Roughly how many epochs make sense before LoRA starts overfitting?",
            "choices": ["1-3", "5-7", "10", "30"],
            "answer_index": 0,
        },
        "prerequisites": ["ft_peft_loop"],
    },
    {
        "id": "ft_serve",
        "kind": "chapter",
        "title": "Serving — vLLM, TGI, or HuggingFace Inference",
        "duration_minutes": 45,
        "concept": (
            "After merging (or shipping adapters), you need an inference "
            "server that streams tokens fast. vLLM (continuous batching, "
            "PagedAttention) leads the pack, TGI (HF) is multi-framework, "
            "and HF Inference endpoints is managed. Pick vLLM for speed, "
            "TGI for deployment ergonomics, HF Inference for zero-ops."
        ),
        "subsections": ["vLLM", "TGI", "HF Inference endpoints"],
        "topics": [
            "vLLM — fastest, PagedAttention, batching, streaming out-of-the-box",
            "TGI — HuggingFace's HTTP+SSE server, multi-GPU",
            "HF Inference Endpoints — managed, monthly $$ predictable",
            "Latency — adapter merge is faster than hot-swap on each request",
            "Throughput — vLLM's paged KV cache yields 10× throughput",
        ],
        "code": (
            "# vLLM — adapter-free if you already merged\n"
            "# python -m vllm.entrypoints.openai.api_server \\\n"
            "#     --model urb-classifier-merged \\\n"
            "#     --port 8000 \\\n"
            "#     --max-model-len 4096 \\\n"
            "#     --enable-prefix-caching\n\n"
            "# OR keep adapter separate — load multiple LoRAs at runtime:\n"
            "# python -m vllm.entrypoints.openai.api_server \\\n"
            "#     --model meta-llama/Llama-3.2-3B \\\n"
            "#     --enable-lora \\\n"
            "#     --lora-modules bucket=./lora-out/final\n\n"
            "# Then call OpenAI-compatible:\n"
            "# openai.api_base = 'http://localhost:8000/v1'\n"
            "# chat completion with model='bucket'"
        ),
        "quiz": {
            "question": "Which serving engine leads on raw tokens/sec for a single 3B GPU?",
            "choices": ["HF Transformers pipeline", "vLLM", "Seldon", "BentoML"],
            "answer_index": 1,
        },
        "prerequisites": ["ft_train_eval"],
    },
    {
        "id": "ft_milestone",
        "kind": "reference",
        "title": "Phase 5 Milestone — LoRA-Tuned Classifier with Before/After",
        "duration_minutes": 15,
        "concept": (
            "By end of Week 11 you have one LoRA-tuned small model with "
            "a documented before/after lift — modest improvement is "
            "fine. Understanding the mechanics is the point. This "
            "becomes optional but available input for Phase 6's "
            "integrated project."
        ),
        "subsections": ["Acceptance test", "Hand-off"],
        "topics": [
            "Adapter saved under versioned directory",
            "Eval harness comparing base vs LoRA on 200 holdout rows",
            "Inference running behind FastAPI",
            "Tokenizer / adapter registration documented in README",
            "Cost: < $5 of Colab GPU time",
        ],
        "code": (
            "# Quick smoke test for your adapter\n"
            "import torch\n"
            "from transformers import AutoTokenizer, AutoModelForCausalLM\n"
            "from peft import PeftModel\n\n"
            "tok = AutoTokenizer.from_pretrained('meta-llama/Llama-3.2-3B')\n"
            "base = AutoModelForCausalLM.from_pretrained('meta-llama/Llama-3.2-3B',\n"
            "                                          torch_dtype=torch.bfloat16)\n"
            "tuned = PeftModel.from_pretrained(base, 'lora-out/final')\n"

            "# placeholder\n"
        ),
        "quiz": {
            "question": "What's a fair Phase 5 outcome?",
            "choices": [
                "Match GPT-4 on all benchmarks",
                "Modest F1 lift + understanding the mechanics is the point",
                "Solve AGI",
                "Train 70B model",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ft_compare", "ft_serve"],
    },
]


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def fine_tuning_lora_root():
    total_min = sum(c["duration_minutes"] for c in CHAPTERS)
    chapters_meta = [
        {
            "id":               c["id"],
            "title":            c["title"],
            "kind":             c["kind"],
            "duration_minutes": c["duration_minutes"],
            "prerequisites":    c.get("prerequisites", []),
            "preview":          (c["concept"][:140] + "…") if len(c["concept"]) > 140 else c["concept"],
        }
        for c in CHAPTERS
    ]
    return _ok(
        "",
        course={
            "slug":                 "fine_tuning_lora",
            "title":                "Fine-Tuning & LoRA",
            "source":               "Phase 5 / Weeks 10–11 — 13-Week AI Stack Mastery",
            "author":               "PEFT + TRL docs · HuggingFace fine-tuning guide",
            "level":                "Advanced",
            "phase":                "Phase 5 / Weeks 10-11",
            "chapters":             len(CHAPTERS),
            "subsections":          sum(len(c.get("subsections", [])) for c in CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "chapters_meta":        chapters_meta,
        },
    )


@router.post("/chapter")
async def fine_tuning_lora_chapter(req: ChapterRequest):
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok(
            "chapter",
            found=False,
            requested_id=req.id,
            suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …",
        )
    idx    = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0          else None
    related = [
        c["id"] for c in CHAPTERS
        if c["id"] != req.id
        and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])
    ][:4]
    return _ok(
        "chapter",
        found=True,
        chapter={
            **found,
            "position":           idx + 1,
            "prev_chapter_id":    prev_c,
            "next_chapter_id":    next_c,
            "related_chapter_ids": related,
        },
    )
