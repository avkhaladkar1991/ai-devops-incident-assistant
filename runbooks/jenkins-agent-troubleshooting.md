
# Jenkins Agent Troubleshooting

## Problem

Jenkins pipeline fails because the Jenkins agent is unavailable or unable to execute build tasks.

Common errors include:
- Agent is offline
- No nodes available
- Connection refused
- Agent disconnected
- SSH connection failed
- Pipeline stuck waiting for an executor
- Agent does not have the required tools

## Possible Root Causes

1. Jenkins agent is offline.
2. Agent process or service is stopped.
3. Network connectivity between controller and agent is unavailable.
4. SSH connectivity is failing.
5. Agent has insufficient executors.
6. Agent workspace permissions are incorrect.
7. Required build tools are missing.
8. Agent disk space is exhausted.
9. Agent Java version is incompatible.
10. Agent configuration or labels do not match the pipeline requirements.

## Investigation Steps

1. Identify the Jenkins agent assigned to the pipeline.
2. Check the agent status in the Jenkins UI.
3. Review Jenkins controller logs.
4. Review Jenkins agent logs.
5. Check network connectivity.
6. Verify the agent process or service.
7. Check available disk space.
8. Verify Java availability and version.
9. Confirm that agent labels match the Jenkinsfile.
10. Review executor availability.

## Diagnostic Commands

### Check Java

```bash
java -version
```

Expected:
- Java should be installed.
- The installed version should be compatible with Jenkins.

### Check disk space

```bash
df -h
```

Expected:
- Filesystems should have sufficient free space.

### Check memory

```bash
free -h
```

Note:
- This command is Linux-specific.

### Check agent processes

```bash
ps -ef | grep -i agent
```

Expected:
- Identify relevant Jenkins agent processes.

### Check network connectivity

```bash
ping <jenkins-controller-host>
```

Note:
- Ping may be disabled by network policy.
- Failure does not necessarily mean Jenkins connectivity is unavailable.

### Check SSH connectivity

```bash
ssh <agent-user>@<agent-host>
```

Expected:
- SSH connection should work when SSH-based agent connectivity is configured.

## Error-to-Cause Mapping

| Error | Likely Cause | Investigation |
|---|---|---|
| Agent is offline | Agent service or connectivity issue | Check agent status and logs |
| No nodes available | Label or agent availability issue | Review pipeline labels |
| Connection refused | Network or service issue | Verify connectivity and service |
| SSH connection failed | SSH configuration or network issue | Review SSH connectivity |
| Pipeline waiting for executor | Executor capacity issue | Review executor availability |
| No space left on device | Disk space exhausted | Check df -h |
| Java not found | Java missing from agent | Check java -version |

## Recommended Solutions

1. Restore the Jenkins agent service or process.
2. Resolve connectivity issues according to network policy.
3. Correct Jenkins agent labels.
4. Ensure sufficient executor capacity.
5. Install required tools through approved configuration management.
6. Resolve workspace permission issues.
7. Address disk space issues through approved cleanup procedures.
8. Verify Java compatibility.

## Prevention

1. Monitor Jenkins agent availability.
2. Maintain standardized Jenkins agent configurations.
3. Monitor disk space and memory.
4. Document agent labels and workloads.
5. Validate agent connectivity periodically.
6. Maintain supported Java versions.
7. Avoid uncontrolled workspace accumulation.

## Troubleshooting Limitations

1. Do not restart agents automatically without approval.
2. Do not delete workspaces without verifying their contents.
3. Do not modify SSH credentials or permissions automatically.
4. Do not change executor configuration automatically.
5. Require engineer approval for remediation actions.
