#!/usr/bin/env bash
# A Windows toast from WSL, for long jobs (deploy.sh pings when it ends).
#
#   bash scripts/notify.sh "lang-pages deploy" "ok: 52 referent images sent"
#
# Uses PowerShell's own app id, which Windows lets show toasts without registering
# one. Best-effort: outside WSL, or if the toast fails, it prints the line and
# returns 0, so it never fails the job it reports on.
title=${1:-lang-pages}
body=${2:-done}
ps=powershell.exe
if ! command -v "$ps" > /dev/null; then
  echo "[notify] $title: $body"
  exit 0
fi
# PowerShell single-quoted strings: double any ' in the text.
t=${title//\'/\'\'}
b=${body//\'/\'\'}
"$ps" -NoProfile -NonInteractive -Command "
  [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > \$null
  \$x = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
  \$n = \$x.GetElementsByTagName('text')
  \$n.Item(0).AppendChild(\$x.CreateTextNode('$t')) > \$null
  \$n.Item(1).AppendChild(\$x.CreateTextNode('$b')) > \$null
  \$id = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
  [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier(\$id).Show([Windows.UI.Notifications.ToastNotification]::new(\$x))
" > /dev/null 2>&1 || echo "[notify] $title: $body"
exit 0
