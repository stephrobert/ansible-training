# Assessment: converge a web server with an idempotent playbook

This assessment checks that you can write, on your own, a playbook that brings
two servers to a precise state and changes nothing on the next run. It has no
course and no hints: you deliver, and the tests read the state of the machines.

## What the assessment checks

- Completing an inventory to target a group of servers.
- Installing, starting and enabling a service with the right modules.
- Opening a service in firewalld, now and across restarts.
- Producing a different page on each machine from its variables.
- Reading a variables file and applying a loop only to the items that meet a
  condition.
- Getting `changed=0` on the second run.

## How it is graded

Six checks of equal weight. The pass mark is **80 %**: one missed check is
tolerated.

1. nginx is installed, running and enabled on web1.lab and web2.lab;
2. the http service is open in firewalld, at runtime and permanently;
3. from control-node.lab, each server answers a page that carries its own name;
4. the active accounts of the variables file exist, the disabled account does
   not;
5. the test replays your playbook: the recap must show `changed=0` on both
   servers;
6. the test replays your playbook with a third, unreachable server in the
   group: web1.lab and web2.lab must finish the play.

Checks 5 and 6 replay your playbook. They are only evaluated once nginx runs on
both servers.

## What the assessment does not impose

Neither the number of tasks, nor the exact content of the page beyond the
machine name, nor the way you write the condition. Only the final state counts,
and the fact that a second run changes nothing.

## Expected time

One hour.

The mission is detailed in [challenge/README.md](challenge/README.md).
