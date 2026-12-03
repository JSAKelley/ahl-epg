# AHL EPG

XMLTV URL: https://raw.githubusercontent.com/JSAKelley/ahl-epg/main/epg.xml

The guide is published after the first successful Actions run. Add the URL in TiviMate under Settings > EPG > EPG sources, assign it to your playlist, then match team channels. Channel IDs use stable HockeyTech team IDs. Game blocks are estimated at three hours. UTC timestamps are converted by the player. No streams or scores are included.

The workflow runs every six hours and can be started manually from Actions > Update AHL EPG > Run workflow. If the upstream feed changes or validation fails, the last successful guide is preserved. The current generator selects the active regular season; playoff and offseason handling require further validation.
