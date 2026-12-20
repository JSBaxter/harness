# fold-tools

Scripts the fold workflow runs once the tasks cut from a parent issue have
closed.

The workflow starts once for each task that closes, and each start is a
fresh checkout of the default branch. For a parent with three tasks, every
script here therefore runs three times against the same parent.
