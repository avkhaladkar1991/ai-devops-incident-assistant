
# Docker Troubleshooting

## Problem

Jenkins build fails with Docker-related errors, such as:
- Cannot run program "docker"
- docker: command not found
- COPY source path not found
- Cannot connect to the Docker daemon
- Permission denied while accessing Docker

## Possible Root Causes

1. Docker CLI is missing from the Jenkins agent.
2. Docker is not available in the agent PATH.
3. Docker daemon is unavailable.
4. Jenkins agent does not have permission to access Docker.
5. Docker build context does not contain the expected source files.
6. Dockerfile COPY paths do not match the repository structure.
7. Jenkins job is running on an agent without Docker support.
8. Docker environment variables or socket configuration are incorrect.

## Investigation Steps

1. Identify the Jenkins build agent where the pipeline is executing.
2. Check whether Docker CLI is installed.
3. Verify that Docker is available in the agent PATH.
4. Check Docker daemon availability.
5. Review agent permissions and Docker socket configuration.
6. Inspect the Dockerfile.
7. Verify the docker build command and build context.
8. Confirm that COPY source paths exist in the build context.
9. Review Jenkins pipeline configuration.
10. Examine the complete Jenkins build log for related errors.

## Diagnostic Commands

### Check Docker CLI availability

```bash
command -v docker
docker --version
```

Expected:
- Docker executable should be available.
- Docker version should be displayed.

### Check Docker daemon

```bash
docker info
```

Expected:
- Docker client should communicate with the daemon.
- Docker server information should be displayed.

### Check current working directory

```bash
pwd
ls -la
```

Expected:
- Confirm the working directory.
- Verify that the expected source files exist.

### Check Docker build context

Review the Docker build command:

```bash
docker build -t my-app .
```

Verify:
- The build context is correct.
- Required files exist within the build context.
- Dockerfile COPY paths match the repository structure.

## Error-to-Cause Mapping

| Error | Likely Cause | Investigation |
|---|---|---|
| docker: command not found | Docker CLI missing or PATH issue | Check command -v docker |
| Cannot connect to Docker daemon | Daemon unavailable or access issue | Check docker info |
| COPY source path not found | Incorrect build context or path | Inspect Dockerfile and context |
| Permission denied | Permission or socket access issue | Review agent access configuration |
| Docker command fails on Jenkins | Agent may lack Docker support | Identify the Jenkins agent and its configuration |

## Recommended Solutions

1. Configure Docker CLI on the appropriate Jenkins agent.
2. Ensure Docker daemon access is available where required.
3. Correct agent permissions using approved security practices.
4. Correct Dockerfile COPY paths.
5. Ensure the build context points to the correct directory.
6. Configure Jenkins jobs to use appropriate Docker-enabled agents.
7. Correct Docker environment or socket configuration where required.

## Prevention

1. Standardize Docker-enabled Jenkins agents.
2. Validate Docker availability before building.
3. Review Dockerfile changes during code review.
4. Maintain consistent repository structure.
5. Validate Docker build context before executing builds.
6. Document Docker configuration requirements for Jenkins agents.

## Troubleshooting Limitations

1. Diagnostic commands should be executed only on the relevant Jenkins agent.
2. Diagnostic commands should not modify the agent or production infrastructure.
3. Docker access should follow organizational security policies.
4. Do not grant unrestricted Docker access to Jenkins agents.
5. Do not modify agent permissions automatically.
6. Require engineer approval for remediation actions.
