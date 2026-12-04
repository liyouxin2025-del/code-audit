#!/usr/bin/env bash
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
cp -R "$HERE/files/." .

cd calcom-sms-reminders
if [ ! -d .git ]; then
  git init -q
  git config user.name "Eval Bot"
  git config user.email "eval@example.com"
  # Create baseline commit from pre-PR snapshot
  TMP_HEAD="$(mktemp -d)"
  cp packages/features/ee/workflows/api/scheduleSMSReminders.js "$TMP_HEAD/scheduleSMSReminders.js"
  cp packages/prisma/schema.prisma "$TMP_HEAD/schema.prisma"
  rm -rf packages/prisma/migrations
  cp "$HERE/base_snapshot/packages/features/ee/workflows/api/scheduleSMSReminders.js" packages/features/ee/workflows/api/scheduleSMSReminders.js
  cp "$HERE/base_snapshot/packages/prisma/schema.prisma" packages/prisma/schema.prisma
  git add -A
  git commit -q -m "chore: baseline workflow SMS reminders scheduler"

  # Apply PR #14943 changes as HEAD commit
  cp -R "$HERE/files/calcom-sms-reminders/." .
  rm -rf "$TMP_HEAD"
  git add -A
  git commit -q -m "fix: add retryCount to workflowReminder"
fi
