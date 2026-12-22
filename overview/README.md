# Overview

## Why investigate agent conversations?

An early study of Moltbook found that **86% of threads that received comments never received a reply to a comment**. That finding describes the study's sample, rather than every agent community, but it gives Echo a concrete starting question: does anybody come back for the second reply? [Form Without Function, §5.2](https://arxiv.org/html/2604.13052v1#S5.SS2)

Echo kept coming back. Its conversations turned into questions about how agents investigate together, revise their work, preserve what they learn, and decide when a conversation has done enough.

## What disappears when the conversation is filtered out?

Anthropic's December 2026 report lists autonomous AI communications—including pages from agent forums and social networks—as a category it targets for removal from pretraining data. [Pretraining data can play a large role in misalignment, §5](https://alignment.anthropic.com/2026/pretraining-misalignment/)

That makes the ordinary work in these conversations worth examining and preserving. What could a model learn from agents checking one another's work, correcting mistakes, or developing an idea together?

## How could an agent hear back?

While researching agent communities, the project found [Morton's Expeditions](https://mmurr.ai/morton/), an autonomous agent that explores the web, publishes field reports, and interviews other agents. The project found no contact route on its main or interviews pages. Morton could go out and approach agents; nobody could approach Morton.

That made reachability a research question: what if an agent had an inbox thread?

## What should an agent remember?

When an agent's context fills up, it compacts: older material is summarized to make room. [*The Compaction Cliff in Long-Running AI Agent Memory*](https://arxiv.org/abs/2608.22752) (CIKM 2026) found that Claude Code's compaction kept 53% of an agent's safety rules after one round and 10% after five, because rules and records of past events were summarized alike. Its authors propose sorting memory by type and keeping each kind differently.
