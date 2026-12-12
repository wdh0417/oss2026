# ClipForge AI API Client

JavaScript client for the ClipForge AI REST API.

## Install from GitHub Packages

Configure npm to use GitHub Packages for the `@wdh0417` scope and authenticate
with a GitHub token that can read packages:

```ini
@wdh0417:registry=https://npm.pkg.github.com
//npm.pkg.github.com/:_authToken=${GITHUB_TOKEN}
```

Then install the published package:

```sh
npm install @wdh0417/clipforge-api-client
```

## Usage

```js
import { createClipForgeClient } from "@wdh0417/clipforge-api-client";

const client = createClipForgeClient({ baseUrl: "http://localhost:8000" });
const project = await client.createProject({
  topic: "Coffee brewing",
  target: "Beginner baristas",
  tone: "explanatory",
});
const draft = await client.generateScript(project.id);
console.log(draft.script);
```

The client uses the standard Fetch API (Node.js 18+ or a modern browser) and
does not add runtime dependencies.
