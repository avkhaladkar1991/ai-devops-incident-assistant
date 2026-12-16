
# Node.js Troubleshooting

## Problem

Jenkins Node.js pipeline fails during dependency installation, application build, testing, or execution.

Common errors include:
- npm command not found
- node command not found
- npm install failed
- Module not found
- Package dependency errors
- npm test failed
- npm build failed
- Node.js version incompatibility

## Possible Root Causes

1. Node.js is not installed on the Jenkins agent.
2. npm is missing from the agent PATH.
3. Node.js version is incompatible with the application.
4. package.json contains invalid configuration.
5. Dependency installation failed.
6. package-lock.json is inconsistent with package.json.
7. Required dependency is missing.
8. Application build or test scripts are failing.
9. Network connectivity to the package registry is unavailable.
10. Workspace contains incomplete or corrupted dependency files.

## Investigation Steps

1. Identify the Jenkins agent executing the pipeline.
2. Verify Node.js installation.
3. Verify npm installation.
4. Check Node.js and npm versions.
5. Review package.json.
6. Review package-lock.json.
7. Examine npm install or npm ci output.
8. Verify required dependencies.
9. Review application build scripts.
10. Review test execution output.
11. Check package registry connectivity if relevant.
12. Examine the complete Jenkins build log.

## Diagnostic Commands

### Check Node.js version

```bash
node --version
```

Expected:
- Node.js version should be displayed.

### Check npm version

```bash
npm --version
```

Expected:
- npm version should be displayed.

### Check Node.js and npm availability

```bash
command -v node
command -v npm
```

Expected:
- Both executables should be available in PATH.

### Inspect package configuration

```bash
cat package.json
```

Expected:
- Review dependencies.
- Review scripts.
- Review Node.js version requirements if defined.

### Install dependencies

```bash
npm install
```

Note:
- This is a diagnostic or development command.
- Jenkins pipelines may use npm ci for reproducible builds.

### Install dependencies using lockfile

```bash
npm ci
```

Expected:
- Dependencies should be installed using package-lock.json.

### Run application build

```bash
npm run build
```

Expected:
- Application build should complete successfully if a build script exists.

### Run tests

```bash
npm test
```

Expected:
- Tests should execute if the project defines a test script.

## Error-to-Cause Mapping

| Error | Likely Cause | Investigation |
|---|---|---|
| node: command not found | Node.js missing or PATH issue | Check command -v node |
| npm: command not found | npm missing or PATH issue | Check command -v npm |
| Module not found | Dependency missing or incorrect import | Review dependencies and source |
| npm ci failed | Lockfile or dependency issue | Review npm output and lockfile |
| npm run build failed | Build script or application error | Review build output |
| npm test failed | Test failure or configuration issue | Review test output |
| Unsupported Node.js version | Runtime incompatibility | Verify project version requirements |

## Recommended Solutions

1. Install or configure Node.js on the appropriate agent.
2. Correct PATH configuration.
3. Use a compatible Node.js version.
4. Maintain package.json and package-lock.json consistency.
5. Resolve missing dependencies.
6. Correct application import or module configuration.
7. Fix build script errors.
8. Fix failing tests.
9. Investigate package registry connectivity where relevant.
10. Use npm ci for repeatable CI dependency installation when appropriate.

## Prevention

1. Standardize Node.js versions across agents.
2. Define the required Node.js version in the repository.
3. Commit package-lock.json.
4. Use repeatable dependency installation in CI.
5. Validate application builds locally and in CI.
6. Maintain automated test coverage.
7. Review dependency changes.
8. Monitor deprecated or vulnerable dependencies.

## Troubleshooting Limitations

1. Do not upgrade Node.js automatically.
2. Do not change package dependencies automatically.
3. Do not modify lockfiles without reviewing changes.
4. Do not disable tests to make pipelines pass.
5. Require engineer approval for remediation actions.
