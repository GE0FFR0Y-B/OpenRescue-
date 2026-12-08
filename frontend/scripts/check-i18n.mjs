// Vérifie : (1) FR et EN ont exactement les mêmes clés ; (2) toute clé t('...') littérale du code existe.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'src')
const fr = (await import(path.join(root, 'i18n/fr.js'))).default
const en = (await import(path.join(root, 'i18n/en.js'))).default
let bad = 0
for (const k of Object.keys(fr)) if (!(k in en)) { console.error('EN manquant :', k); bad++ }
for (const k of Object.keys(en)) if (!(k in fr)) { console.error('FR manquant :', k); bad++ }
const files = []
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).forEach((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : /\.jsx?$/.test(e.name) && files.push(path.join(d, e.name))))
walk(root)
const dyn = []
for (const f of files) {
  const src = fs.readFileSync(f, 'utf8')
  for (const m of src.matchAll(/\bt\(\s*'([^']+)'/g)) if (!(m[1] in fr)) { console.error(`Clé absente (${path.basename(f)}) :`, m[1]); bad++ }
  for (const m of src.matchAll(/\bt\(\s*`([^`$]*)\$\{/g)) dyn.push(m[1])
}
// préfixes dynamiques : au moins une clé doit exister
for (const p of new Set(dyn)) if (!Object.keys(fr).some((k) => k.startsWith(p))) { console.error('Préfixe dynamique sans clé :', p); bad++ }
console.log(`${Object.keys(fr).length} clés FR / ${Object.keys(en).length} clés EN, ${files.length} fichiers analysés.`)
process.exit(bad ? 1 : 0)
