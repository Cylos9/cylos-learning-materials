# Set up your PC for the AGV simulator

Install three tools, get the code, and run it in two terminals. Plan for about 20 minutes, most of it waiting for installers.

Commands are given for Windows 10 / 11 and Ubuntu 24.04.

![Two terminals on your PC: the C# server and the web dev server](two-terminals.svg)

The browser loads the page from Terminal 2. Its calls to `/api` are forwarded to Terminal 1, where the C# simulation runs.

## What each tool is, and what it does here

Three tools are required. An editor is optional but makes the walkthroughs easier.

| Tool              | What it is                                                                                    | Its role in AGV-FMS                                                                                  | Version                   |
|-------------------|-----------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------|---------------------------|
| Git               | Version control: keeps the history of the code and syncs it with GitHub.                      | Clones the private repo, pulls each milestone branch I push, and pushes your own changes.            | 2.x                       |
| .NET SDK          | Microsoft's C# toolkit: compiler, runtime, the `dotnet` command and the NuGet package client. | Builds the five C# projects in `src/` and `tests/`, runs the tests, the CLI and the server.          | 10.0 LTS (10.0.404 today) |
| Node.js + npm     | A JavaScript runtime outside the browser; npm is its package manager and comes with it.       | Runs Vite, which compiles the TypeScript in `web/` and serves the GUI; npm installs its 23 packages. | 26 LTS (26.14.0 today)    |
| Editor (optional) | VS Code with the C# Dev Kit extension, or Visual Studio or Rider if you already use one.      | Reading code, jumping to definitions, setting breakpoints in an algorithm.                           | any current               |

Staying on .NET 9 instead: change `net10.0` to `net9.0` in the five `.csproj` files. Note that .NET 9 stopped getting security fixes on November 10, 2026.

## Install the tools

**Windows**

Use `winget`, Windows' own package manager, in PowerShell. Each line installs one tool from its official publisher. Windows may ask for administrator approval.

```
winget install --id Git.Git -e
winget install Microsoft.DotNet.SDK.10
winget install --id OpenJS.NodeJS.LTS -e
# optional editor
winget install --id Microsoft.VisualStudioCode -e
```

Then **close and reopen PowerShell** so it sees the new commands. If you prefer clicking through installers, the same files are on [git-scm.com](https://git-scm.com/downloads), [dotnet.microsoft.com](https://dotnet.microsoft.com/download/dotnet/10.0) and [nodejs.org](https://nodejs.org/en/download).

**Ubuntu**

Git and the .NET 10 SDK come from Ubuntu's own repository. Ubuntu's Node.js is too old for Vite, so install Node with nvm, the version manager that nodejs.org points to.

```
sudo apt update
sudo apt install -y git dotnet-sdk-10.0 gh
# Node.js via nvm (downloads and runs nvm's install script from GitHub)
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.8/install.sh | bash
# open a new terminal, then:
nvm install 26
```

On Ubuntu 22.04, add Microsoft's package feed first: see [Install .NET on Linux](https://learn.microsoft.com/dotnet/core/install/linux). `gh` is GitHub's command-line tool, used below to sign in.

## Check that all three answer

```
git --version
dotnet --version
node --version
npm --version
```

Expect `git version 2.x`, `10.0.x`, `v26.x` and `11.x` or similar. A "not recognized" error means the terminal was opened before the install: open a new one.

## Get the code

**Windows**

The repo is private. On the first clone, Git opens a browser window to sign in to GitHub; approve it once and Git remembers.

**Ubuntu**

The repo is private. Sign in once with `gh`, which also lets `git` use that sign-in.

```
gh auth login
gh auth setup-git
```

```
git clone https://github.com/Cylos9/AGV-FMS.git
cd AGV-FMS
git switch milestone-1-skeleton
```

## Run the tests and one headless run

The first build downloads the test packages from nuget.org, so it takes a minute.

```
dotnet test
dotnet run --project src/AgvSim.Cli -- scenarios/baseline-independent.json
```

Expect `Passed! - Failed: 0, Passed: 13`, then a metrics table ending with `Collisions 203 (vertex 179, edge 24)`.

## Start the GUI in two terminals

Start the server first; leave both terminals open while you use the GUI. Stop either with `Ctrl+C`.

**Terminal 1, in AGV-FMS**

```
dotnet run --project src/AgvSim.Server
```

**Terminal 2, in AGV-FMS**

```
cd web
npm install
npm run dev
```

Open <http://localhost:5173>. Press Play: AGVs drive, red crosses mark collisions. `npm install` is needed only the first time and after package changes.

## What downloads the first time

- **From nuget.org** (on `dotnet test`): xunit 2.9.3, xunit.runner.visualstudio 3.1.4, Microsoft.NET.Test.Sdk 17.14.1, coverlet.collector 6.0.4 and their dependencies. Stored in your user's NuGet cache.
- **From npmjs.com** (on `npm install`): react, react-dom, vite, @vitejs/plugin-react, typescript, @types/react, @types/react-dom; 23 packages in all, stored in `web/node_modules`.
- Nothing else: the GUI loads no web fonts or scripts from the internet.

## If something goes wrong

| You see                                          | Do this                                                                                                                    |
|--------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------|
| "dotnet" or "node" not recognized                | Close and reopen the terminal (on Ubuntu, for Node, run `nvm use 26`).                                                     |
| NETSDK1045: does not support targeting .NET 10.0 | An older SDK is being used. Install the .NET 10 SDK, or switch the projects to `net9.0` as noted above.                    |
| GUI shows "Cannot reach the server"              | Terminal 1 is not running, or still starting. Start it, then reload the page.                                              |
| Port 5080 or 5173 already in use                 | Stop the other program, or change the port in `src/AgvSim.Server/Properties/launchSettings.json` and `web/vite.config.ts`. |
| Vite complains about the Node version            | Vite 8 needs Node 20.19 or newer. Install Node 26 as above.                                                                |

Versions checked on December 6, 2026. Sources: [.NET 10 downloads](https://dotnet.microsoft.com/download/dotnet/10.0), [.NET support policy](https://dotnet.microsoft.com/platform/support/policy), [Install .NET on Windows](https://learn.microsoft.com/dotnet/core/install/windows), [Node.js releases](https://nodejs.org/about/releases/), [nvm](https://github.com/nvm-sh/nvm), [winget](https://learn.microsoft.com/windows/package-manager/winget).
