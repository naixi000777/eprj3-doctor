// 读取 raw API 证据，打印紧凑器件表，便于设定验收断言。
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const raw = fileURLToPath(new URL('../../docs/evidence/acceptance/raw', import.meta.url));
for (const f of readdirSync(raw).filter(x => x.endsWith('.api.json'))) {
	const env = JSON.parse(readFileSync(`${raw}/${f}`, 'utf8').replace(/^﻿/, ''));
	const v = env.value ?? {};
	console.log(`\n===== ${f} (ok=${env.ok}) =====`);
	if (v.ctx) console.log('ctx.project.uuid=', v.ctx.project?.uuid, 'board=', v.ctx.board?.name, 'doc.type=', v.ctx.doc?.type, 'boards=', (v.ctx.boards ?? []).map(b => b.name).join(','));
	if (v.components) {
		console.log('componentCount=', v.componentCount, 'getAll=', JSON.stringify(v.getAll));
		for (const c of v.components) console.log(`  ${c.designator || '(none)'} | val=${c.value} | mfr=${c.manufacturerId} | sup=${c.supplierId} | fp=${c.footprintUuid ? 'Y' : 'N'} | bom=${c.addIntoBom} | id=${c.primitiveId}`);
	}
	if (v.boards && Array.isArray(v.boards) && v.boards[0]?.components) {
		for (const b of v.boards) {
			console.log(`BOARD ${b.name} count=${b.components?.length ?? 0} getAll=${JSON.stringify(b.getAll)} ${b.skipped ?? ''} ${b.error ?? ''}`);
			for (const c of b.components ?? []) console.log(`  ${c.designator || '(none)'} | val=${c.value} | mfr=${c.manufacturerId} | sup=${c.supplierId} | fp=${c.footprintUuid ? 'Y' : 'N'} | bom=${c.addIntoBom} | id=${c.primitiveId}`);
		}
	}
	if (v.guard) console.log('guard=', JSON.stringify(v.guard));
	if (v.activeDoc) console.log('activeDoc=', JSON.stringify(v.activeDoc));
	if (v.getAllWithSchActive) console.log('getAllWithSchActive=', JSON.stringify(v.getAllWithSchActive));
	if (v.getAllInSch) console.log('getAllInSch=', JSON.stringify(v.getAllInSch));
	if (v.result) console.log('result=', JSON.stringify(v.result), 'body=', v.body);
	if (v.before) console.log('switch before=', v.before?.uuid, 'after=', v.after?.uuid, 'switched=', v.switched, 'afterCollect=', JSON.stringify(v.afterCollect));
	if (v.getCurrentProjectInfo) console.log('bare getCurrentProjectInfo=', JSON.stringify(v.getCurrentProjectInfo), 'getAll=', JSON.stringify(v.pcb_PrimitiveComponent_getAll));
	if (v.projectRaw) console.log('projectRaw.hasLastModifiedAt=', v.projectRaw.hasLastModifiedAt, 'lastModifiedAt=', v.projectRaw.lastModifiedAt, 'keys=', v.projectRaw.keys.join(','));
}