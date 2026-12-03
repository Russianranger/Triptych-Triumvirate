"""Regenerate core 9333 additive content from the exact upstream release archive."""
from pathlib import Path
import zipfile,re,hashlib,json
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('archive',type=Path)
args=parser.parse_args()
source=Path(__file__).resolve().parents[2]/'common/database'
archive=args.archive;assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()=='3908a260b68d2507d4a470bf1a29bf8ee7a3840943c3b66c5482280018a7e836'
allowed=('merc_armorinfo','merc_inventory','merc_merchant_entries','merc_merchant_template_entries','merc_merchant_templates','merc_name_types','merc_npc_types','merc_spell_list_entries','merc_spell_lists','merc_stance_entries','merc_stats','merc_subtypes','merc_templates','merc_types','merc_weaponinfo')
statements={t:[] for t in allowed};active=None;parts=[]
with zipfile.ZipFile(archive) as z,z.open('release-peq.sql') as stream:
 for raw in stream:
  line=raw.decode()
  if active is None:
   m=re.match(r'(?:CREATE TABLE|INSERT INTO) `([^`]+)`',line)
   if not m or m[1] not in allowed:continue
   active=m[1];parts=[]
  parts.append(line)
  if line.rstrip().endswith(';'):
   statements[active].append(''.join(parts));active=None
sql="-- TRASC core 9333: restore only missing static mercenary tables.\n-- Source: saltamontes5k/Triptych-Triumvirate release-2026-12-01 release-peq.zip\n-- SHA256: 3908a260b68d2507d4a470bf1a29bf8ee7a3840943c3b66c5482280018a7e836\n-- Owned mercs, buffs, characters and bots are never touched.\nDROP PROCEDURE IF EXISTS trasc_restore_missing_merc_content;\nCREATE PROCEDURE trasc_restore_missing_merc_content()\nBEGIN\n"
counts={}
for table in allowed:
 st=statements[table];assert st and st[0].startswith('CREATE TABLE');counts[table]={'statements':len(st),'sha256':hashlib.sha256(''.join(st).encode()).hexdigest()}
 stage='_trasc_seed_'+table
 sql+=f"IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema=DATABASE() AND table_name='{table}') THEN\nDROP TABLE IF EXISTS `{stage}`;\n"
 sql+=''.join(s.replace('`'+table+'`','`'+stage+'`') for s in st)
 sql+=f"RENAME TABLE `{stage}` TO `{table}`;\nEND IF;\n"
sql+='END;\nCALL trasc_restore_missing_merc_content();\nDROP PROCEDURE trasc_restore_missing_merc_content;\n'
merc=sql
tables=('achievements','achievement_components','achievement_category_associations','achievement_categories','achievement_criteria','achievement_associations');collected={t:[] for t in tables};allcategories={};table=None
with zipfile.ZipFile(archive) as z,z.open('release-peq.sql') as stream:
 for raw in stream:
  line=raw.decode().strip()
  if line.startswith('INSERT INTO `'):
   table=line.split('`')[1];continue
  if not line.startswith('('):continue
  if table not in tables:continue
  row=line.rstrip(',;');ints=row[1:].split(',',3)
  if table=='achievement_categories':allcategories[int(ints[0])]=(int(ints[1]),row)
  else:
   # The dump's low-ID base criteria predate Custom's 7,000,000+ overlay.
   # Importing the overlay here would invalidate its staged migrations.
   if table!='achievement_criteria' or int(ints[0])<100000:
    collected[table].append(row)
categories={int(row[1:].split(',')[0]) for row in collected['achievement_category_associations']}
for cid in list(categories):
 while cid:
  categories.add(cid);cid=allcategories[cid][0]
collected['achievement_categories']=[allcategories[k][1] for k in sorted(categories)]
assert len(collected['achievements'])>100 and len(collected['achievement_components'])>100
catalog_sql='-- Missing achievement catalog prerequisite rows from the same pinned Dec 1 upstream snapshot.\n-- Add definitions only; never replace an existing row or player achievement progress.\nSET NAMES utf8mb4;\n'
for table in ('achievement_categories','achievements','achievement_components','achievement_category_associations','achievement_associations','achievement_criteria'):
 catalog_sql+='INSERT IGNORE INTO `'+table+'` VALUES\n'+',\n'.join(collected[table])+';\n'

merc=merc.replace('CREATE PROCEDURE trasc_restore_missing_merc_content()', 'DELIMITER $$\nCREATE PROCEDURE trasc_restore_missing_merc_content()').replace('END;\nCALL trasc_restore_missing_merc_content();','END$$\nDELIMITER ;\nCALL trasc_restore_missing_merc_content();')
combined=merc+catalog_sql
chunks=[combined[i:i+12000] for i in range(0,len(combined),12000)]
text='// Generated from the pinned upstream release; see TRASC_CONTENT_PREREQUISITES.md.\nstatic const std::string kTrascMissingMercContent = std::string(R"TRASCMERC('+chunks[0]+')TRASCMERC")'+''.join(' +\nR"TRASCMERC('+q+')TRASCMERC"' for q in chunks[1:])+';\n'
(source/'trasc_merc_content.inc').write_text(text)
print(json.dumps({'merc_tables':counts,'catalog_rows':{t:len(v) for t,v in collected.items()},'include_sha256':hashlib.sha256(text.encode()).hexdigest()},indent=2))
