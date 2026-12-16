#!/usr/bin/env bash
# 仅克隆目录中列出的公开上游仓库；浅克隆，固定记录 commit。
set -uo pipefail
DEST="/workspace/evidence-schema-0ex7hzu4/ctdna-modeling-work/external_repos"
mkdir -p "$DEST"
repos=(
 nf-core/oncoanalyser nf-core/sarek nf-core/methylseq nf-core/tools
 broadinstitute/ichorCNA OpenOmics/fragmentomics samtools/bcftools stan-dev/cmdstanpy
 span-ai-labs/oncotraj scverse/scanpy scverse/anndata scverse/scvi-tools scverse/squidpy
 scverse/pertpy sanderlab/scPerturb MathCancer/PhysiCell CompuCell3D/CompuCell3D
 TRON-Bioinformatics/deepctmut
)
for r in "${repos[@]}"; do
  name="${r##*/}"
  if [ -d "$DEST/$name/.git" ]; then echo "SKIP $name"; continue; fi
  echo "CLONE $r"
  if git clone --depth 1 --single-branch --no-tags "https://github.com/$r.git" "$DEST/$name" >"$DEST/$name.clone.log" 2>&1; then
    echo "OK $name"
  else
    echo "FAIL $r :: $(tail -2 "$DEST/$name.clone.log" | tr '\n' ' ')"
    rm -rf "$DEST/$name"
    echo "$r" >> "$DEST/FAILED.txt"
  fi
done
