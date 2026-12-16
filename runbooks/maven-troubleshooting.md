
# Maven Troubleshooting

## Problem
Jenkins build fails with:
Non-readable POM
pom.xml: input contained no data

## Possible Root Causes
1. pom.xml is empty.
2. Incorrect repository checkout or workspace.
3. pom.xml was overwritten or generated incorrectly.
4. Git checkout retrieved an unexpected file version.
5. Pipeline is executing Maven from the wrong directory.

## Investigation Steps
1. Verify the pom.xml file exists.
2. Check its file size.
3. Inspect the file contents.
4. Verify the Jenkins workspace.
5. Review Git checkout and commit information.
6. Check the pipeline working directory.

## Recommended Solutions
1. Restore a valid pom.xml from source control.
2. Correct the repository checkout or workspace path.
3. Fix any pipeline step that overwrites pom.xml.
4. Validate the POM before running Maven.

## Prevention
1. Validate pom.xml during pull requests.
2. Keep build configuration in source control.
3. Avoid accidental file overwrites.
4. Validate the workspace before Maven execution.

## Safety
Do not overwrite or restore project files automatically.
Require engineer approval before modifying source files.

