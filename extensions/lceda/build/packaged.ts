/*
 * Modified by EPRJ3 Doctor contributors: require the Apache-2.0 license and third-party notice to be present before packaging the extension.
 * Derived from easyeda-api-sdk v1.6.32 (template generated from commit 4a474e7299f604e636ec97c11627cd5b69bf64b3); see LICENSES/Apache-2.0.txt and THIRD_PARTY_NOTICES.md.
 */
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';
import fs from 'fs-extra';

import extensionConfig from '../extension.json' with { type: 'json' };

import { fixUuid, getPackageFileList, packageExtension, testUuid } from './utils.ts';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

/**
 * 主逻辑方法
 */
function main() {
	if (!testUuid(extensionConfig.uuid)) {
		const newExtensionConfig = { ...extensionConfig };
		// @ts-expect-error - Removing default property from extension config
		delete newExtensionConfig.default;
		newExtensionConfig.uuid = fixUuid(extensionConfig.uuid);
		fs.writeJsonSync(path.join(__dirname, '../extension.json'), newExtensionConfig, { spaces: '\t', EOL: '\n', encoding: 'utf-8' });
	}

	const rootDir = path.join(__dirname, '../');
	const extensionName = extensionConfig.name ?? 'extension';
	const extensionVersion = extensionConfig.version ?? '1.0.0';
	const outputPath = path.join(__dirname, 'dist', `${extensionName}_v${extensionVersion}.eext`);

	// FIX-25：模板 Apache-2.0 全文必须真实进入扩展包，缺失则构建失败（不以 README 声明代替）。
	const packagedFiles = getPackageFileList(rootDir);
	for (const required of ['LICENSE', 'THIRD_PARTY_NOTICES.md', 'LICENSES/Apache-2.0.txt']) {
		if (!packagedFiles.includes(required)) {
			console.error(`Packaging failed: required license file missing from package list: ${required}`);
			process.exit(1);
		}
	}

	packageExtension(rootDir, outputPath).then(() => {
		console.log(`Packaging complete: ${outputPath}`);
	}).catch((err) => {
		console.error('Packaging failed:', err);
		process.exit(1);
	});
}

main();
