# -*- coding: utf-8 -*-
"""PRC characters / history / localisation 校验脚本"""

import re
import os
import sys

BASE = r"C:\Users\ZhenJiuZhe\Documents\Paradox Interactive\Hearts of Iron IV\mod\Bloodshed_fourteen_years"

chars_path = os.path.join(BASE, "common", "characters", "PRC.txt")
hist_path = os.path.join(BASE, "history", "countries", "PRC.txt")
loc_path = os.path.join(BASE, "localisation", "simp_chinese", "r_characters_l_simp_chinese.yml")

errors = []
warnings = []

# ========== 1. 解析 characters/PRC.txt ==========
print("=" * 60)
print("校验 1: characters/PRC.txt 结构")
print("=" * 60)

with open(chars_path, "r", encoding="utf-8-sig") as f:
    chars_content = f.read()

# 去掉注释行（# 开头，允许前导空白），避免把已隐藏的块当成有效定义
chars_content = '\n'.join(l for l in chars_content.split('\n') if not l.lstrip().startswith('#'))

# 提取所有顶级角色块（只匹配行首 tab 开头的 PRC_xxx = {，跳过嵌套的 idea_token）
# 顶级角色 ID 特征：行首恰好一个 tab，然后 PRC_xxx，然后 = {
char_pattern = re.compile(r'^\t(PRC_\w+)\s*=\s*\{', re.MULTILINE)
char_ids_found = [m.group(1) for m in char_pattern.finditer(chars_content)]

# 对每个角色 ID，提取它的完整 body（从该行到匹配的闭合 }）
characters = {}
lines = chars_content.split('\n')
for i, line in enumerate(lines):
    m = char_pattern.match(line)
    if m:
        cid = m.group(1)
        # 找到对应的闭合大括号
        depth = line.count('{') - line.count('}')
        j = i + 1
        while j < len(lines) and depth > 0:
            depth += lines[j].count('{') - lines[j].count('}')
            j += 1
        characters[cid] = '\n'.join(lines[i:j])

print(f"发现 {len(characters)} 个角色定义:")
for cid in sorted(characters.keys()):
    print(f"  - {cid}")

# 检查重复 ID
char_ids = list(characters.keys())
if len(char_ids) != len(set(char_ids)):
    dupes = [x for x in char_ids if char_ids.count(x) > 1]
    errors.append(f"重复角色 ID: {set(dupes)}")

# ========== 2. 检查 desc 配对 ==========
print("\n" + "=" * 60)
print("校验 2: desc target 配对")
print("=" * 60)

# 提取所有 PRC_XXX_leader_desc 引用
desc_refs = re.findall(r'desc\s*=\s*(PRC_\w+)_leader_desc', chars_content)
for ref in desc_refs:
    if ref not in characters:
        errors.append(f"desc 引用不存在的角色: desc = {ref}_leader_desc (角色 {ref} 未定义)")

# 检查每个有 advisor/corps_commander/country_leader 的角色是否有正确的 desc
# 应该指向自己的 _leader_desc
for cid, body in characters.items():
    # 找所有子块里的 desc 行
    sub_desc_pattern = re.findall(r'\bdesc\s*=\s*(PRC_\w+)_leader_desc', body)
    for d in sub_desc_pattern:
        if d != cid:
            errors.append(f"角色 {cid} 的 desc 指向 {d}_leader_desc (应为 {cid}_leader_desc)")

# ========== 3. 检查 idea_token 配对 ==========
print("\n" + "=" * 60)
print("校验 3: idea_token 配对")
print("=" * 60)

idea_tokens = re.findall(r'idea_token\s*=\s*(PRC_\w+)', chars_content)
print(f"发现 {len(idea_tokens)} 个 idea_token 引用:")
for t in idea_tokens:
    print(f"  - {t}")

# 检查 idea_token 所属角色
for cid, body in characters.items():
    tokens_in_char = re.findall(r'idea_token\s*=\s*(PRC_\w+)', body)
    for token in tokens_in_char:
        # token 应该以角色 ID 开头（除了尾部的 _H 或 _P）
        expected_prefix = cid
        if not token.startswith(expected_prefix):
            # 特殊情况：博古和李德有 _P 和 _H 两个 advisor
            errors.append(f"角色 {cid} 的 idea_token={token} 不属于该角色 (应以 {cid} 开头)")

# ========== 4. 检查 history/countries/PRC.txt 引用 ==========
print("\n" + "=" * 60)
print("校验 4: history/countries/PRC.txt 引用")
print("=" * 60)

with open(hist_path, "r", encoding="utf-8-sig") as f:
    hist_content = f.read()

hist_content = '\n'.join(l for l in hist_content.split('\n') if not l.lstrip().startswith('#'))

recruits = re.findall(r'recruit_character\s*=\s*(PRC_\w+)', hist_content)
retires = re.findall(r'retire_character\s*=\s*(PRC_\w+)', hist_content)

print(f"recruit_character 引用 ({len(recruits)} 个):")
for r in recruits:
    print(f"  - {r}")
    if r not in characters:
        errors.append(f"history recruit 了未定义的角色: {r}")

print(f"\nretire_character 引用 ({len(retires)} 个):")
for r in retires:
    print(f"  - {r}")
    if r not in characters:
        warnings.append(f"history retire 了未定义的角色: {r}")

# 检查重复 recruit
if len(recruits) != len(set(recruits)):
    dupes = [x for x in recruits if recruits.count(x) > 1]
    warnings.append(f"history 重复 recruit 角色: {set(dupes)}")

# ========== 5. 检查本地化键 ==========
print("\n" + "=" * 60)
print("校验 5: 本地化键完整")
print("=" * 60)

with open(loc_path, "r", encoding="utf-8-sig") as f:
    loc_content = f.read()

loc_keys = set(re.findall(r'^(PRC_\w+):\s*"', loc_content, re.MULTILINE))

print(f"本地化文件包含 {len(loc_keys)} 个 PRC_ 键")

# 每个角色需要 name + _leader_desc
for cid in sorted(characters.keys()):
    needed = [cid, f"{cid}_leader_desc"]
    for nk in needed:
        if nk not in loc_keys:
            errors.append(f"缺失本地化键: {nk} (角色 {cid})")

# ========== 6. 检查 events/PRC.txt 引用 ==========
print("\n" + "=" * 60)
print("校验 6: events/PRC.txt 引用")
print("=" * 60)

events_path = os.path.join(BASE, "events", "PRC.txt")
if os.path.exists(events_path):
    with open(events_path, "r", encoding="utf-8-sig") as f:
        events_content = f.read()
    
    # 找所有 PRC_ 角色引用
    event_refs = set(re.findall(r'\b(PRC_\w+)\b', events_content))
    # 过滤掉非角色引用（如 event id, idea 等）
    # 只保留在 recruit/retire/promote 命令里的
    cmd_refs = set()
    for cmd in ["recruit_character", "retire_character", "promote_character"]:
        cmd_refs.update(re.findall(cmd + r'\s*=\s*(PRC_\w+)', events_content))
    
    print(f"events/PRC.txt 命令里引用的角色: {len(cmd_refs)} 个")
    for r in sorted(cmd_refs):
        print(f"  - {r}")
        if r not in characters:
            warnings.append(f"events 引用了未在 characters 里定义的角色: {r}")

# ========== 7. 输出总结 ==========
print("\n" + "=" * 60)
print("校验总结")
print("=" * 60)

if errors:
    print(f"\n❌ 发现 {len(errors)} 个错误:")
    for e in errors:
        print(f"  [ERROR] {e}")
else:
    print("\n✅ 无错误!")

if warnings:
    print(f"\n⚠️  发现 {len(warnings)} 个警告:")
    for w in warnings:
        print(f"  [WARN]  {w}")
else:
    print("\n✅ 无警告!")

if not errors and not warnings:
    print("\n🎉 全部通过!")

sys.exit(0 if not errors else 1)
