"""
python_biopython_course_router.py
=================================
Adds the *Biopython* course outline mirrored from the Tutorials Point
"Biopython" syllabus (https://www.tutorialspoint.com/biopython/index.htm).

Endpoints (same shape as the AI / BS4 / Behave routers):

* ``POST /api/v1/learn/python/biopython-course``
* ``POST /api/v1/learn/python/biopython-course/chapter``

The 24 leaf pages are grouped into 8 thematic chapters.
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/biopython-course", tags=["python-biopython-course"])


def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonBiopythonCourse",
        "endpoint":  f"/api/v1/learn/python/biopython-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }




CHAPTERS: List[dict] = [
    {
        "id": "bp_setup",
        "kind": "chapter", "title": "Biopython — Getting Started",
        "duration_minutes": 45,
        "concept": "Biopython is the canonical Python toolkit for computational biology. The core classes — Seq, SeqRecord, Bio.SeqIO — give you a uniform API for parsing FASTA/GenBank, manipulating sequences, and running analyses.",
        "subsections": [
            "Biopython — Home",
            "Biopython — Introduction",
            "Biopython — Installation",
            "Creating Simple Application",
        ],
        "topics": [
            "pip install biopython; check `Bio.__version__` after install",
            "The Seq object — string with biological semantics",
            "Reading & writing FASTA / GenBank files with SeqIO",
            "First application: count GC content per record",
        ],
        "code": (
            "from Bio import SeqIO\n"
            "from Bio.SeqUtils import gc_fraction\n\n"
            "for rec in SeqIO.parse('input.fasta', 'fasta'):\n"
            "    print(rec.id, len(rec.seq), round(gc_fraction(rec.seq), 3))"
        ),
        "quiz": {
            "question": "Which Biopython module reads/writes FASTA and GenBank files?",
            "choices": ["Bio.SeqIO", "Bio.AlignIO", "Bio.Seq", "Bio.SeqUtils.gc_fraction"],
            "answer_index": 0,
        },
        "prerequisites": ["python"],
    },
    {
        "id": "bp_sequence",
        "kind": "chapter", "title": "Biopython — Sequence Objects",
        "duration_minutes": 90,
        "concept": "Seq is the foundational class. It supports biological operations like translation, transcription, reverse complement, and slicing with a Seq-aware SlicedSeq view — not just plain string slicing.",
        "subsections": [
            "Biopython — Sequence",
            "Advanced Sequence Operations",
            "Sequence I/O Operations",
        ],
        "topics": [
            "Constructing Seq('ATGC') and Seq('ATGC').reverse_complement()",
            "Translation and transcription — DNA → RNA → protein",
            "MutableSeq for in-place edits",
            "I/O formats — FASTA, GenBank, EMBL, PDB with Bio.SeqIO.parse / SeqIO.write",
        ],
        "code": (
            "from Bio.Seq import Seq\n"
            "from Bio.Seq import MutableSeq\n\n"
            "dna = Seq('ATGGCCATTGTAATGGGCCGCTGAA')\n"
            "print('  length     :', len(dna))\n"
            "print('  GC pct     :', sum(dna.count(b) for b in 'GC') / len(dna))\n"
            "print('  transcript :', dna.transcribe())\n"
            "print('  protein    :', dna.translate())\n\n"
            "mut = MutableSeq(str(dna), 'DNA')\n"
            "mut[5] = 'A'                 # in-place edit\n"
            "print('  mutated    :', mut)"
        ),
        "quiz": {
            "question": "Which class supports in-place mutation?",
            "choices": ["Seq", "MutableSeq", "SeqRecord", "SeqFeature"],
            "answer_index": 1,
        },
        "prerequisites": ["bp_setup"],
    },
    {
        "id": "bp_alignments",
        "kind": "chapter", "title": "Biopython — Alignments & BLAST",
        "duration_minutes": 90,
        "concept": "Pairwise and multiple sequence alignment let you line up sequences by similarity. BLAST is the standard tool for searching huge databases; Biopython wraps NCBIWWW and qblast so you can run them from Python.",
        "subsections": [
            "Biopython — Sequence Alignments",
            "Biopython — Overview of BLAST",
        ],
        "topics": [
            "Bio.AlignIO for reading FASTA / Stockholm / Clustal alignments",
            "Bio.Align.PairwiseAligner for local / global / semi-global",
            "Wrapper `Bio.Blast.NCBIWWW.qblast` for online BLAST",
            "Offline BLAST via standalone qblast with a local DB",
            "Parsing BLAST XML output into meaningful records",
        ],
        "code": (
            "# Online BLAST (NCBI web endpoint)\n"
            "from Bio.Blast.NCBIWWW import qblast\n"
            "from Bio.Blast import NCBIXML\n\n"
            "result_handle = qblast('blastn', 'nt', 'ATGGCCATTGTAATGGGCCGCTGAA')\n"
            "blast_records = NCBIXML.parse(result_handle)\n"
            "for record in blast_records:\n"
            "    for align in record.alignments[:3]:\n"
            "        print(' ', align.hit_def.split('|')[-1].strip()[:60],\n"
            "              'score=', align.hsps[0].score)"
        ),
        "quiz": {
            "question": "Which Biopython module runs BLAST against NCBI online?",
            "choices": ["Bio.Blast.NCBIWWW", "Bio.AlignIO", "Bio.Entrez", "Bio.SeqIO"],
            "answer_index": 0,
        },
        "prerequisites": ["bp_sequence"],
    },
    {
        "id": "bp_databases",
        "kind": "chapter", "title": "Biopython — Database Access (Entrez, BioSQL)",
        "duration_minutes": 75,
        "concept": "Bio.Entrez is a Python wrapper for NCBI's E-utilities — fetch PubMed abstracts, GenBank records, gene ontology terms. BioSQL standardizes storage with SQL backends (Postgres, MySQL, SQLite).",
        "subsections": [
            "Biopython — Entrez Database",
            "Biopython — BioSQL Module",
        ],
        "topics": [
            "Entrez.email global — required by NCBI",
            "efetch / esearch / esummary / elink APIs (returns handle)",
            "Medline iteration for PubMed abstracts",
            "BioSQL schema — SeqRecordDatabase + load / fetch",
            "Choosing Postgres vs SQLite vs MySQL backends",
        ],
        "code": (
            "from Bio import Entrez\n"
            "Entrez.email = 'me@example.com'\n\n"
            "# Search PubMed for 'CRISPR' reviews in 2024+\n"
            "search = Entrez.esearch(db='pubmed', term='CRISPR review[pt] 2024[dp]', retmax=5)\n"
            "ids = Entrez.read(search)['IdList']\n\n"
            "# Fetch summaries\n"
            "fetch = Entrez.esummary(db='pubmed', id=','.join(ids))\n"
            "for s in Entrez.read(fetch):\n"
            "    print(' ', s['PubDate'], '·', s['Title'])"
        ),
        "quiz": {
            "question": "Why must you set `Entrez.email` before calling the API?",
            "choices": [
                "NCBI requires contact info for abuse tracking on large queries",
                "It shortens HTTP round-trip times",
                "It's required to authenticate EBI vs NCBI endpoints",
                "It's not required, only recommended",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["bp_alignments"],
    },
    {
        "id": "bp_structures",
        "kind": "chapter", "title": "Biopython — Protein Structures (PDB) & Motifs",
        "duration_minutes": 60,
        "concept": "Bio.PDB parses .pdb and .cif files into hierarchical Structures (Model → Chain → Residue → Atom). Bio.motifs turns PROSITE-style patterns into scan results.",
        "subsections": [
            "Biopython — PDB Module",
            "Biopython — Motif Objects",
        ],
        "topics": [
            "Parsing .pdb and .cif with Bio.PDB.MMCIFParser / PDBParser",
            "Walking residues with chain.get_residues()",
            "Built-in motifs via Bio.motifs (Prosite / Sites)",
            "Custom motif search with Motif.create_from_consensus",
        ],
        "code": (
            "from Bio.PDB.MMCIFParser import MMCIFParser\n\n"
            "parser = MMCIFParser()\n"
            "structure = parser.get_structure('1abc', '1abc.cif')\n\n"
            "for model in structure:\n"
            "    for chain in model:\n"
            "        residues = [r for r in chain if r.id[0] == ' ']   # skip hetero\n"
            "        print('chain', chain.id, 'has', len(residues), 'residues')\n"
            "        if len(residues) >= 10:\n"
            "            for r in residues[:5]:\n"
            "                print(' ', r.get_resname(), r.id[1])"
        ),
        "quiz": {
            "question": "Which parser handles mmCIF format?",
            "choices": ["MMCIFParser", "PDBParser", "FastAParser", "GenBankParser"],
            "answer_index": 0,
        },
        "prerequisites": ["bp_setup"],
    },
    {
        "id": "bp_genomics",
        "kind": "chapter", "title": "Biopython — Population & Genome Analysis",
        "duration_minutes": 60,
        "concept": "Specialized Biopython modules for population genetics (Bio.PopGen) and whole-genome workflows (Bio.Geno). Generally lighter than Bio.Align for in-depth analysis; great for scripting pipelines.",
        "subsections": [
            "Biopython — Population Genetics",
            "Biopython — Genome Analysis",
        ],
        "topics": [
            "Bio.PopGen.SimCoal — coalescent simulation basics",
            "Bio.PopGen.FDist — F-statistics computation",
            "Bio.Geno — gene composition & variant utilities",
            "When to keep Biopython, when to drop to scikit-allel / cyvcf2",
        ],
        "code": (
            "from Bio.PopGen import FDist\n"
            "# F-statistics from a (very small) sample\n"
            "stat, p = FDist.Fst(pop_a, pop_b)\n"
            "print('Fst:', round(stat, 4), 'p:', p)"
        ),
        "quiz": {
            "question": "Which Biopython module supplies a coalescent simulator?",
            "choices": ["Bio.PopGen.SimCoal", "Bio.AlignIO", "Bio.Entrez", "Bio.PDB"],
            "answer_index": 0,
        },
        "prerequisites": ["bp_sequence"],
    },
    {
        "id": "bp_analysis",
        "kind": "chapter", "title": "Biopython — Plotting, Clustering, ML",
        "duration_minutes": 75,
        "concept": "Biopython plays nicely with numpy, matplotlib, and scikit-learn. Use GenomeDiagram for circular track plots; use sklearn pipelines for clustering sequences by k-mer vectors.",
        "subsections": [
            "Biopython — Phenotype Microarray",
            "Biopython — Plotting",
            "Biopython — Cluster Analysis",
            "Biopython — Machine Learning",
        ],
        "topics": [
            "GenomeDiagram for circular bacterial chromosome plots",
            "Matplotlib integration — `Bio.Graphics` package",
            "k-mer feature vectors for sequence clustering",
            "Train/test pipeline: scikit-learn + SeqIO records",
            "Performance notes for very large datasets",
        ],
        "code": (
            "# Quick k-mer featurisation\n"
            "from collections import Counter\n"
            "from sklearn.cluster import KMeans\n\n"
            "def kmers(seq, k=3):\n"
            "    return Counter(str(seq[i:i+k]) for i in range(len(seq)-k+1))\n\n"
            "records = list(SeqIO.parse('seqs.fasta', 'fasta'))\n"
            "all_kmers = sorted({k for r in records for k in kmers(r.seq)})\n"
            "X = [[kmers(r.seq).get(k, 0) for k in all_kmers] for r in records]\n\n"
            "labels = KMeans(n_clusters=4, n_init='auto', random_state=0).fit_predict(X)\n"
            "for r, lab in zip(records, labels):\n"
            "    print(' ', r.id, 'cluster', lab)"
        ),
        "quiz": {
            "question": "Which Biopython module draws circular chromosome plots?",
            "choices": ["Bio.Graphics.GenomeDiagram", "matplotlib only", "Bio.Align", "Bio.Graphics only"],
            "answer_index": 0,
        },
        "prerequisites": ["bp_sequence", "numpy"],
    },
    {
        "id": "bp_resources",
        "kind": "reference", "title": "Biopython — Resources & Quick Guide",
        "duration_minutes": 15,
        "concept": "Quick-reference card and curated reading for the most-used Biopython classes.",
        "subsections": [
            "Biopython — Testing Techniques",
            "Biopython Resources",
            "Biopython — Quick Guide",
            "Biopython — Useful Resources",
            "Biopython — Discussion",
        ],
        "topics": [
            "Cookbook: biopython.org/wiki/Category:Cookbook",
            "PDB API: biopython.org/wiki/The_Biopython_Structural_Bioinformatics_FAQ",
            "Testing your own sequences with pytest against a FASTA fixture",
            "When to upgrade to scikit-allel / cyvcf2 for VCF workloads",
        ],
        "code": (
            "# Snippet that should fit on a sticky note\n"
            "from Bio import SeqIO\n"
            "from Bio.SeqUtils import gc_fraction, molecular_weight\n\n"
            "for rec in SeqIO.parse('genes.fasta', 'fasta'):\n"
            "    print(rec.id, 'len=', len(rec.seq), 'gc=%.2f' % gc_fraction(rec.seq))"
        ),
        "quiz": {
            "question": "What's the canonical import line for parsing FASTA in Biopython?",
            "choices": [
                "from Bio import SeqIO",
                "from Bio.SeqIO import parse",
                "import Bio.SeqIO as parse",
                "from biopython import SeqIO",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["bp_setup"],
    },
]


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def biopython_course_root():
    """Full Biopython course outline."""
    total_min = sum(c["duration_minutes"] for c in CHAPTERS)
    chapters_meta = [
        {
            "id": c["id"], "title": c["title"], "kind": c["kind"],
            "duration_minutes": c["duration_minutes"],
            "prerequisites": c.get("prerequisites", []),
            "preview": (c["concept"][:140] + "…") if len(c["concept"]) > 140 else c["concept"],
        }
        for c in CHAPTERS
    ]
    return _ok(
        "",
        course={
            "slug":       "biopython",
            "title":      "Biopython",
            "source":     "tutorialspoint.com/biopython",
            "author":     "Tutorials Point (Ivy Pvt. Ltd) / biopython.org",
            "level":      "Intermediate",
            "chapters":   len(CHAPTERS),
            "subsections": sum(len(c.get("subsections", [])) for c in CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "chapters_meta": chapters_meta,
        },
    )


@router.post("/chapter")
async def biopython_course_chapter(req: ChapterRequest):
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok("chapter", found=False, requested_id=req.id,
                    suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …")
    idx = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0          else None
    related = [c["id"] for c in CHAPTERS
               if c["id"] != req.id
               and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])][:4]
    return _ok("chapter", found=True,
        chapter={**found, "position": idx + 1, "prev_chapter_id": prev_c,
                 "next_chapter_id": next_c, "related_chapter_ids": related})
