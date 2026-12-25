# Slack integration setup

## Development application

1. Create a Slack app in a development workspace you control.
2. Add a bot token with least-privilege scopes: `channels:read`, `channels:history`, `chat:write`, and `users:read`.
3. Install the app to the development workspace.
4. Invite the bot to the designated development channel.
5. Store the bot token as a credential reference.

Do not request admin, user-token, or workspace-wide write scopes.

## RelayForge configuration

```json
{
  "api_base_url": "https://slack.com/api",
  "allowed_channel_ids": ["C123"]
}
```

Channel discovery and message reads are filtered to `allowed_channel_ids` when that list is non-empty.

Sensitive notifications still require existing policy and approval boundaries. Phase 3 does not send live Slack messages unless an operator explicitly authorizes a designated development channel.

## Local contract tests

Use `http://localhost:8090/slack/api` with a fixture token. Fixture success is labeled simulated.

## Live verification

```
export RELAYFORGE_SLACK_BOT_TOKEN=...
export RELAYFORGE_LIVE_SLACK_CHANNEL=C123
export RELAYFORGE_AUTHORIZE_SLACK_POST=yes
make verify-live
```

The write step is skipped unless `RELAYFORGE_AUTHORIZE_SLACK_POST=yes` and a channel ID are both set.
