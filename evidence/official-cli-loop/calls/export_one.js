// Invoke one official manufacturing-data getter, inspect it, then save it with
// the official filesystem API. Args are supplied through `invoke --args`.
const a = __CLI__.args;
if (!a || !a.kind || !a.fileName || !a.outDir || !a.storedName) {
  throw new Error("export_one requires kind, fileName, outDir, storedName");
}
const t0 = Date.now();
const result = {
  kind: a.kind,
  fileName: a.fileName,
  outDir: a.outDir,
  storedName: a.storedName,
  startedAt: new Date().toISOString(),
  apiArgs: a.apiArgs || null
};
async function describe(file) {
  if (file === undefined) return { returned: "undefined" };
  if (file === null) return { returned: "null" };
  const d = {
    returned: typeof file,
    tag: Object.prototype.toString.call(file),
    constructorName: file && file.constructor && file.constructor.name,
    ownKeys: file && typeof file === "object" ? Object.keys(file).slice(0, 30) : [],
    size: typeof file.size === "number" ? file.size : null,
    type: typeof file.type === "string" ? file.type : null,
    name: typeof file.name === "string" ? file.name : null,
    lastModified: typeof file.lastModified === "number" ? file.lastModified : null
  };
  if (file instanceof Blob) {
    const head = new Uint8Array(await file.slice(0, 16).arrayBuffer());
    d.headHex = Array.from(head).map(x => x.toString(16).padStart(2, "0")).join(" ");
    d.isBlobInstance = true;
  } else {
    d.isBlobInstance = false;
  }
  return d;
}
try {
  let p;
  if (a.kind === "gerber") {
    // Default-argument path: exactly one fileName argument.
    p = eda.pcb_ManufactureData.getGerberFile(a.fileName);
  } else if (a.kind === "bom") {
    p = eda.pcb_ManufactureData.getBomFile(a.fileName, a.fileType || "xlsx");
  } else if (a.kind === "pnp") {
    p = eda.pcb_ManufactureData.getPickAndPlaceFile(a.fileName, a.fileType || "xlsx", a.unit || "mm");
  } else {
    throw new Error("Unsupported kind: " + a.kind);
  }
  const file = await p;
  result.getterMs = Date.now() - t0;
  result.generatedAt = new Date().toISOString();
  result.file = await describe(file);
  if (!file) {
    result.ok = false;
    result.error = "Official getter returned empty: " + String(file);
    result.totalMs = Date.now() - t0;
    return result;
  }
  if (!(file instanceof Blob)) {
    result.ok = false;
    result.error = "Official getter result is not a Blob/File";
    result.totalMs = Date.now() - t0;
    return result;
  }
  if (file.size <= 0) {
    result.ok = false;
    result.error = "Official getter returned zero-byte Blob";
    result.totalMs = Date.now() - t0;
    return result;
  }
  const saveStart = Date.now();
  // Keep forward slashes; outDir is an existing directory under our own workspace.
  const saved = await eda.sys_FileSystem.saveFileToFileSystem(a.outDir + "/" + a.storedName, file);
  result.saveMs = Date.now() - saveStart;
  result.saved = saved;
  result.destination = a.outDir + "/" + a.storedName;
  result.ok = saved === true;
  if (!result.ok) result.error = "saveFileToFileSystem returned " + String(saved);
} catch (e) {
  result.ok = false;
  result.error = String(e && e.stack || e);
  result.totalMs = Date.now() - t0;
}
return result;
