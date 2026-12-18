# codex/notification-inbox

Add a responsive dispatcher and admin inbox. Open the matching order, filter unread activity, mark individual updates read and see the state of the email job. Refresh the first page every 20 seconds.

Dispatch staff can check what changed without searching all orders or opening an email client.

Requires #43 and the authenticated staff workspace. #44 processes queued jobs in local development. Combine the account-management navigation entry from #40 when both are present. A successful mail receipt means the sink accepted it.

## Verification

Frontend type checks, ESLint, five unit tests and container build passed. Chrome test created a delivery, opened the order from its update, marked it read and verified persistence after reload. Checked 1440px and 390px layouts with synthetic data.

Codex assisted Ayaz with all changed files, tests and documentation. Independent review pending.

![Desktop](notification-inbox/inbox-desktop.png)
![Mobile](notification-inbox/inbox-mobile.png)

## Для защиты

В личной ленте диспетчер видит новые события доставки, может перейти к заказу и отметить событие как прочитанное. У других сотрудников оно останется непрочитанным.
