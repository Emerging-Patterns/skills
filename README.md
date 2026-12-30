![skills](https://raw.githubusercontent.com/Emerging-Patterns/.github/main/assets/banners/skills.png)

# skills

Shared Claude Code skills for Emerging-Patterns [Bend 2](https://github.com/bendlang/bend) projects, packaged as a plugin marketplace.

See [docs/plugins.md](docs/plugins.md) for the plugin and skill catalog.

## Install

Add the marketplace and install a plugin in Claude Code:

```text
/plugin marketplace add Emerging-Patterns/skills
/plugin install bend-spec@emerging-patterns
```

To configure the marketplace per repository, add it to `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "emerging-patterns": { "source": { "source": "github", "repo": "Emerging-Patterns/skills" } }
  },
  "enabledPlugins": { "bend-spec@emerging-patterns": true }
}
```

## Usage

Once installed, Claude Code activates matching skills automatically or on request in your session.
