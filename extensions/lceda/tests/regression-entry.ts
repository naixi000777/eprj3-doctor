// 针对性回归入口：导出被测函数，供 run_regression.mjs 注入 mock eda 后调用。
export { collectPcbComponents, collectProjectContext, snapshotComponent } from '../src/doctor/collect';
export { runChecks, materialFinding, buildReport, RULES_RUN, RULES_MATERIAL_ONLY } from '../src/doctor/checks';
export { evaluateMaterialSpec, lookupByManufacturerPart } from '../src/doctor/materials';
export { compareElectrical, parseElectrical } from '../src/doctor/electrical';
export { locateComponent, clearLocate } from '../src/doctor/locate';
export type { ComponentSnapshot, CollectResult } from '../src/doctor/types';