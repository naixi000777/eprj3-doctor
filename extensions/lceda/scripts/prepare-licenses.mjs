// 将 easyeda-api-sdk 模板的 Apache-2.0 原字节全文（含 JLCEDA 署名）随扩展源码固化，供打包进 .eext。
// 仓库内存在根级 canonical 文本时按原字节同步；独立扩展源码树则校验已提交副本，缺文件/缺条款/哈希不符直接构建失败。
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const rel = 'LICENSES/Apache-2.0.txt';
const dest = path.join(root, rel);
const canonical = path.resolve(root, '../../docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt');
const expectedSha256 = '4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4';
const markers = [
	'Apache License',
	'Version 2.0, January 2004',
	'TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION',
	'Copyright [2024] JLCEDA',
];
const sha256 = bytes => crypto.createHash('sha256').update(bytes).digest('hex');

if (fs.existsSync(canonical)) {
	const canonicalBytes = fs.readFileSync(canonical);
	// 仅同步哈希与上游精确一致、带 JLCEDA 署名的 SDK 专属全文；通用 Apache 模板不替换已固化副本。
	if (sha256(canonicalBytes) === expectedSha256) {
		fs.mkdirSync(path.dirname(dest), { recursive: true });
		const current = fs.existsSync(dest) ? fs.readFileSync(dest) : null;
		if (!current || !current.equals(canonicalBytes))
			fs.copyFileSync(canonical, dest);
	}
}
if (!fs.existsSync(dest))
	throw new Error(`missing third-party license source: ${rel}`);
const licenseBytes = fs.readFileSync(dest);
const actualSha256 = sha256(licenseBytes);
if (actualSha256 !== expectedSha256)
	throw new Error(`Apache-2.0 license bytes/hash mismatch: ${rel} sha256=${actualSha256}`);
const license = licenseBytes.toString('utf8');
for (const marker of markers) {
	if (!license.includes(marker))
		throw new Error(`incomplete Apache-2.0 text (${marker}): ${rel}`);
}
const notice = path.join(root, 'THIRD_PARTY_NOTICES.md');
if (!fs.existsSync(notice))
	throw new Error('missing THIRD_PARTY_NOTICES.md');
console.log(`licenses ready -> ${rel} (${licenseBytes.length} bytes, sha256=${actualSha256}), THIRD_PARTY_NOTICES.md`);
