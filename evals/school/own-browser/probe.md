# What was tried before Noir's own browser was built (23 December 2026)

Chrome 159 and Edge 159 on Windows 11, throwaway profiles in a temporary folder, against the made-up school of
`school.js` on this computer. Nothing of the user's own browser was touched. The scripts are in `probes/`; the
play of what was then built is `real_browser.py` (`real_browser.json`).

| Question | What happened, in both browsers |
| --- | --- |
| Can Python on Windows drive a browser by its debugging pipe, with no port? | Yes: two inherited handles, `--remote-debugging-pipe --remote-debugging-io-pipes=`. |
| What does a browser driven that way say of itself? | `navigator.webdriver` is true and its user agent says HeadlessChrome. Nothing is done to hide either. |
| Can one of the site's own lists be asked from a page on a list address? | Yes: a `fetch` from a page at `/api/v1/users/self` is same-origin and carries the sign-in. |
| Can a file be loaded when the site sends the browser on to its file store? | The page's own `fetch` is refused (another origin). `Network.loadNetworkResource` follows the site's redirect and hands the bytes over. |
| Is a sign-in with a date on it kept when the window closes five seconds later? | Yes. So the browser does write its cookies down as it closes. |
| Is a sign-in with **no** date on it (what a course site gives) kept? | **No**, in six set-ups: nothing set; `session.restore_on_startup` written by hand into the profile's settings file (the browser left the line there and did not act on it); `--restore-last-session` on the later start, or on the sign-in window too; background mode left on; the profile started once before; the window left open 40 seconds. The profile's own cookie file had no row for it. |
| What made the first tries look as if it was kept? | The made-up school's front page signed in whoever loaded it, and a browser told to restore its session opens its last tabs again: the tab signed in afresh. The school's sign-in was made to work once only, and the tabs are forgotten before every start. |
| What does keep it? | "Continue where you left off", set on the browser's **own settings page** (`chrome.settingsPrivate.setPref("session.restore_on_startup", 1)`, through the pipe, on `chrome://settings/onStartup` or `edge://settings/startHomeNTP`). After that, a sign-in made in an ordinary window, closed as a person closes one, was still there at two later starts with no window and no switch, and again after signing out and in. |
| Does a browser set that way load pages by itself at the next start? | Yes, the tabs it had open. With `Default/Sessions` removed first it opens none of them. |

So: Noir sets that one setting on its own profile before the first sign-in, forgets the tabs before every start,
signs the user in through an ordinary window with nothing driving it, and reads with a driven browser that has no
window. None of this was tried on a real school.
