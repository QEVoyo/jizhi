# 基智多智能体学习平台 (Jizhi Learn) — 系统说明书

> **文档版本** `2.7` · **最后更新** 2026-12-08
>
> **维护者** 基智开发团队 · **许可证** 未指定
>
> 基于 FastAPI + Vue 3 + Supabase + DeepSeek 的全栈 AI 学习平台
>
> 文档分类与「一次改动要动哪些文档」见 [README.md](./README.md)。

---

## 目录

1. [系统概述](#1-系统概述)
   - 1.1 [项目定位与设计理念](#11-项目定位与设计理念)
   - 1.2 [核心能力矩阵](#12-核心能力矩阵)
   - 1.3 [适用场景](#13-适用场景)
2. [技术架构](#2-技术架构)
   - 2.1 [总体架构图](#21-总体架构图)
   - 2.2 [技术栈分层详解](#22-技术栈分层详解)
   - 2.3 [关键设计决策](#23-关键设计决策)
3. [环境要求与安装部署](#3-环境要求与安装部署)
   - 3.1 [硬件与软件要求](#31-硬件与软件要求)
   - 3.2 [后端安装与配置](#32-后端安装与配置)
   - 3.3 [前端安装与配置](#33-前端安装与配置)
   - 3.4 [数据库初始化](#34-数据库初始化)
   - 3.5 [开发环境启动](#35-开发环境启动)
   - 3.6 [生产环境部署](#36-生产环境部署)
4. [项目结构与模块说明](#4-项目结构与模块说明)
   - 4.1 [完整目录树](#41-完整目录树)
   - 4.2 [后端模块职责](#42-后端模块职责)
   - 4.3 [前端模块职责](#43-前端模块职责)
5. [核心业务模块](#5-核心业务模块)
   - 5.1 [学科计划系统](#51-学科计划系统)
     - 5.1.1 [业务流程全景](#511-业务流程全景)
     - 5.1.2 [考纲体系](#512-考纲体系)
     - 5.1.3 [诊断摸底流程](#513-诊断摸底流程)
     - 5.1.4 [每日任务与做题流程](#514-每日任务与做题流程)
     - 5.1.5 [知识点掌握度算法](#515-知识点掌握度算法)
     - 5.1.6 [错题本机制](#516-错题本机制)
     - 5.1.7 [真题套卷系统](#517-真题套卷系统exampaper)
   - 5.2 [AI 对话系统](#52-ai-对话系统)
     - 5.2.1 [主对话系统 — 多智能体主对话](#521-主对话系统chatarea-多智能体主对话)
     - 5.2.2 [小基语音助手 — 人格化 AI 伴侣](#522-小基语音助手xiaojicall-人格化-ai-伴侣)
     - 5.2.3 [SSE 流式响应处理流水线](#523-sse-流式响应处理流水线)
     - 5.2.4 [个性化 System Prompt 构建流水线](#524-个性化-system-prompt-构建流水线)
     - 5.2.5 [多模态集成（Vision）](#525-多模态集成vision)
     - 5.2.6 [对话后处理与系统集成](#526-对话后处理与系统集成)
   - 5.3 [学程系统](#53-学程系统)
     - 5.3.1 [双轨积分体系](#531-双轨积分体系)
     - 5.3.2 [三阶任务体系](#532-三阶任务体系)
     - 5.3.3 [领取动画流水线](#533-领取动画流水线)
     - 5.3.4 [25 个成就](#534-25-个成就)
     - 5.3.5 [数据表与 API](#535-数据表与-api)
   - 5.4 [社区模块](#54-社区模块)
     - 5.4.1 [动态广场](#541-动态广场communityfeed)
     - 5.4.2 [好友系统](#542-好友系统communityfriends)
     - 5.4.3 [私聊](#543-私聊communitychat)
     - 5.4.4 [好友排行](#544-好友排行rank)
     - 5.4.5 [学习成果卡](#545-学习成果卡communityprofilecard)
     - 5.4.6 [后端架构](#546-后端架构)
   - 5.5 [资源库](#55-资源库)
     - 5.5.1 [掌握度看板](#551-掌握度看板)
     - 5.5.2 [五大功能 Tab](#552-五大功能-tab)
     - 5.5.3 [错题本机制（学科计划侧）](#553-错题本机制学科计划侧)
     - 5.5.4 [知识点掌握度算法（EWMA）](#554-知识点掌握度算法ewma)
     - 5.5.5 [题目生成 Agent 流水线](#555-题目生成-agent-流水线)
     - 5.5.6 [资源库数据模型与持久化策略](#556-资源库数据模型与持久化策略)
   - 5.6 [评估中心](#56-评估中心)
     - 5.6.1 [学情报告](#561-学情报告evaluationreport)
     - 5.6.2 [评估表](#562-评估表evaluationtable)
     - 5.6.3 [学习规划](#563-学习规划learningplan)
   - 5.7 [个人画像（维度宇宙）](#57-个人画像维度宇宙)
     - 5.7.1 [3D 场景架构](#571-3d-场景架构)
     - 5.7.2 [九维详情](#572-九维详情)
     - 5.7.3 [后端数据聚合](#573-后端数据聚合evaluationpy)
   - 5.8 [消息中心](#58-消息中心)
     - 5.8.1 [消息点注册表](#581-消息点注册表全站唯一定义)
     - 5.8.2 [写入唯一入口](#582-写入唯一入口utilsnotificationpy)
     - 5.8.3 [已读的三条路径](#583-已读的三条路径)
     - 5.8.4 [每日学习推荐（三合一）](#584-每日学习推荐三合一--独立学习页)
     - 5.8.5 [每日生成与定时](#585-每日生成与定时servicesdaily_generatorpy--daily_schedulerpy)
     - 5.8.6 [角标、轮询与接口](#586-角标轮询与接口)
     - 5.8.7 [设置](#587-设置)
     - 5.8.8 [详情：七种形态](#588-详情七种形态2026-10-08)
     - 5.8.9 [桌面通知](#589-桌面通知2026-10-08)
     - 5.8.10 [帮助中心 Q&A](#5810-帮助中心-qa)
     - 5.8.11 [邮件通知（2026-10-17 改版）](#5811-邮件通知2026-10-17-改版)
   - 5.9 [工具箱](#59-工具箱)
     - 5.9.0 [整体架构](#590-整体架构)
     - 5.9.1 [打卡](#591-打卡)
     - 5.9.2 [倒计时](#592-倒计时)
     - 5.9.3 [计时器](#593-计时器)
     - 5.9.4 [学习日志](#594-学习日志)
     - 5.9.5 [学情报告（工具版）](#595-学情报告工具版)
     - 5.9.6 [API 端点汇总](#596-api-端点汇总)
     - 5.9.7 [通用 Upsert 模式](#597-通用-upsert-模式)
   - 5.10 [API 模型中心](#510-api-模型中心预览形式)
     - 5.10.1 [页面结构与预览形式](#5101-页面结构与预览形式)
     - 5.10.2 [模型清单](#5102-模型清单)
     - 5.10.3 [自配 Key（演示）](#5103-自配-key演示)
     - 5.10.4 [后期规划：用户自带 Key](#5104-后期规划用户自带-key)
     - 5.10.7 [实现状态与规划](#5107-实现状态与规划)
   - 5.11 [账号体系与登录](#511-账号体系与登录)
     - 5.11.0 [为什么去掉「扫码登录 + 账号绑定」](#5110-为什么去掉扫码登录--账号绑定2026-09-28)
     - 5.11.1 [小程序登录（当前实现）](#5111-小程序登录当前实现)
     - 5.11.2 [不用「账号合并」的补法](#5112--这里有个洞以及不用账号合并的补法)
     - 5.11.2b [向后兼容](#5112b-向后兼容当时特意确认过)
     - 5.11.2c [已删除的端点（历史）](#5112c-已删除的端点历史勿再引用)
     - 5.11.3 [自签 JWT 双模认证](#5113-自签-jwt-双模认证auth_middlewarepy)
     - 5.11.4 [小程序登录](#5114-小程序登录)
     - 5.11.5 [环境配置](#5115-环境配置)
     - 5.11.6 [状态管理与并发控制](#5116-登录态管理与并发控制当前实现)
     - 5.11.7 [错误处理矩阵](#5117-错误处理矩阵当前实现)
     - 5.11.8 [安全加固](#5118-安全加固)
     - 5.11.9 [小程序登录差异](#5119-小程序登录差异)
   - 5.12 [管理后台](#512-管理后台)
     - 5.12.1 [后端架构设计](#5121-后端架构设计)
     - 5.12.2 [功能全景](#5122-功能全景)
     - 5.12.3 [仪表盘统计聚合算法](#5123-仪表盘统计聚合算法)
     - 5.12.4 [三级角色体系](#5124-三级角色体系)
     - 5.12.5 [题库批量导入流水线](#5125-题库批量导入流水线)
     - 5.12.6 [审计日志](#5126-审计日志admin_audit_logs)
     - 5.12.7 [管理员 API 完整参考](#5127-管理员-api-完整参考admin-前缀)
   - 5.13 [统一设置中心](#513-统一设置中心settings)
     - 5.13.1 [十大模块](#5131-十大模块)
     - 5.13.2 [个人中心去重](#5132-个人中心去重profile-信息展示页)
   - 5.14 [智能体中心](#514-智能体中心)
     - 5.14.1 [数据设计与触点清单](#5141-数据设计与触点清单)
     - 5.14.2 [聚合路由](#5142-聚合路由)
     - 5.14.3 [磨合规则引擎](#5143-磨合规则引擎)
     - 5.14.4 [前端页面](#5144-前端页面)
   - 5.15 [词条本](#515-词条本)
     - 5.15.1 [词条生命周期](#5151-词条生命周期)
     - 5.15.2 [数据设计](#5152-数据设计)
     - 5.15.3 [后端 API](#5153-后端-api)
     - 5.15.4 [前端交互](#5154-前端交互)
   - 5.16 [视频库](#516-视频库2026-09-04-新建)
     - 5.16.1 [生成引擎与分镜脚本](#5161-生成引擎与分镜脚本)
     - 5.16.2 [广场·详情·互动](#5162-广场详情互动)
     - 5.16.3 [播放器与视觉语言](#5163-播放器与视觉语言)
     - 5.16.4 [数据表与后台](#5164-数据表与后台)
   - 5.17 [自定义快捷键](#517-自定义快捷键2026-09-28-新增)
     - 5.17.1 [目录结构](#5171-目录结构)
     - 5.17.2 [为什么要有「分发器」这一层](#5172-为什么要有分发器这一层)
     - 5.17.3 [存储：本地缓存 + 账号权威](#5173-存储本地缓存--账号权威)
     - 5.17.4 [一个不存在过的动作](#5174-一个不存在过的动作)
   - 5.18 [异步任务队列（Redis + arq）](#518-异步任务队列redis--arq2026-09-28-新增)
     - 5.18.1 [为什么需要](#5181-为什么需要)
     - 5.18.2 [一个重要取舍：不是所有 create_task 都该迁](#5182-一个重要取舍不是所有-create_task-都该迁)
     - 5.18.3 [落地与约束](#5183-落地与约束)
     - 5.18.4 [考试批量分析没有迁](#5184--考试批量分析没有迁理由是它还不满足前提)
   - 5.19 [页面命名册与功能树](#519-页面命名册与功能树2026-10-16-新增)
     - 5.19.1 [pageMeta 是页面清单的唯一数据源](#5191-utilspagemetajs-是页面清单的唯一数据源)
     - 5.19.2 [功能树 /xiaoji/tree](#5192-功能树-xiaojitree)
     - 5.19.3 [前端端到端检查集](#5193-前端端到端检查集-_devtoolswebcheck)
     - 5.19.4 [法律文件页与注册协议门禁](#5194-法律文件页与注册协议门禁2026-10-17-新增)
   - 5.20 [首屏性能与接口审计](#520-首屏性能与接口审计2026-10-17-新增)
     - 5.20.1 [Element Plus 按需加载](#5201-element-plus-按需加载)
     - 5.20.2 [Vercel 缓存头](#5202-vercel-缓存头)
     - 5.20.3 [接口审计规则](#5203-接口审计规则)
     - 5.20.4 [渐进式图片 ProgressiveImage](#5204-渐进式图片-progressiveimage2026-10-17-新增)
   - 5.21 [性能与实时交互（2026-10-30 新增）](#521-性能与实时交互2026-10-30-新增)
     - 5.21.1 [入口 JS 与 Element Plus 二次修复](#5211-入口-js-与-element-plus-二次修复)
     - 5.21.2 [骨架屏与乐观 UI](#5212-骨架屏与乐观-ui)
     - 5.21.3 [社区私聊 WebSocket](#5213-社区私聊-websocket)
     - 5.21.4 [小基流式渲染节流](#5214-小基流式渲染节流)
     - 5.21.5 [后端查询并发与 N+1](#5215-后端查询并发与-n1)
     - 5.21.6 [静态资源与图片](#5216-静态资源与图片)
     - 5.21.7 [部署、验证与未做项](#5217-部署验证与未做项)
   - 5.22 [页面驻扎小基（2026-10-30 新增）](#522-页面驻扎小基2026-10-30-新增)
     - 5.22.1 [循环动画](#5221-循环动画)
     - 5.22.2 [按页面的专属动作](#5222-按页面的专属动作)
     - 5.22.3 [扩展方式](#5223-扩展方式)
   - 5.23 [任务中心与上传任务托管（2026-10-31 新增；2026-11-02 补任务控制）](#523-任务中心与上传任务托管2026-10-31-新增2026-11-02-补任务控制)
     - 5.23.1 [状态机](#5231-状态机)
     - 5.23.2 [队列与并发](#5232-队列与并发)
     - 5.23.3 [真实进度与轨迹](#5233-真实进度与轨迹)
     - 5.23.4 [跨页与取消](#5234-跨页与取消)
     - 5.23.5 [任务字段与每用户串行](#5235-任务字段与每用户串行2026-11-02)
     - 5.23.6 [暂停 / 继续](#5236-暂停--继续)
     - 5.23.7 [取消 / 删除 / 重试](#5237-取消--删除--重试)
     - 5.23.8 [部署前置](#5238-部署前置)
   - 5.24 [记忆流：页面路线记忆（2026-11-04 新增）](#524-记忆流页面路线记忆2026-11-04-新增)
     - 5.24.1 [记什么](#5241-记什么)
     - 5.24.2 [推什么](#5242-推什么)
     - 5.24.3 [展示与交互](#5243-展示与交互)
     - 5.24.4 [性能、隐私与未做](#5244-性能隐私与未做)
     - 5.24.5 [自定义路线：我的路线](#5245-自定义路线我的路线)
   - 5.25 [页面事件感知（2026-11-11 新增）](#525-页面事件感知2026-11-11-新增)
     - 5.25.1 [事件总线](#5251-事件总线)
     - 5.25.2 [反应规则](#5252-反应规则)
     - 5.25.3 [展示与交互](#5253-展示与交互)
     - 5.25.4 [已接入页面](#5254-已接入页面)
     - 5.25.5 [性能与未做](#5255-性能与未做)
   - 5.26 [调参圆桌（2026-11-11 新增）](#526-调参圆桌2026-11-11-新增)
     - 5.26.1 [工作流](#5261-工作流)
     - 5.26.2 [四个角色](#5262-四个角色)
     - 5.26.3 [硬边界与落库](#5263-硬边界与落库)
     - 5.26.4 [API 与前端](#5264-api-与前端)
     - 5.26.5 [验证与未做](#5265-验证与未做)
   - 5.27 [全局小队协作面板（2026-11-12 新增）](#527-全局小队协作面板2026-11-12-新增)
     - 5.27.1 [入口与展示](#5271-入口与展示)
     - 5.27.2 [数据与图布局](#5272-数据与图布局)
     - 5.27.3 [真实团队出题入口](#5273-真实团队出题入口)
     - 5.27.4 [性能与未做](#5274-性能与未做)
   - 5.28 [智能体闭环：知识库、校验修复、调度与复盘（2026-11-12 新增）](#528-智能体闭环知识库校验修复调度与复盘2026-11-12-新增)
     - 5.28.1 [知识库定义与多源检索](#5281-知识库定义与多源检索)
     - 5.28.2 [校验-修复-落库](#5282-校验-修复-落库)
     - 5.28.3 [动态调度](#5283-动态调度)
     - 5.28.4 [7 天复盘与自动回滚](#5284-7-天复盘与自动回滚)
     - 5.28.5 [API 与前端](#5285-api-与前端)
     - 5.28.6 [验证与未做](#5286-验证与未做)
     - 5.28.7 [业务页落地：生成题目页的团队出题（2026-11-14）](#5287-业务页落地生成题目页的团队出题2026-11-14)
     - 5.28.8 [交卷解析接入团队（2026-11-14）](#5288-交卷解析接入团队2026-11-14)
     - 5.28.9 [AI 出考卷接入团队（2026-11-15）](#5289-ai-出考卷接入团队2026-11-15)
     - 5.28.10 [考卷讲解视频接入团队（2026-11-15）](#52810-考卷讲解视频接入团队2026-11-15)
   - 5.29 [游戏入口与超大地图（2026-11-15 替换 3D 预览）](#529-游戏入口与超大地图2026-11-15-替换-3d-预览)
   - 5.30 [资源库「试卷」页签（2026-11-15 新增）](#530-资源库试卷页签2026-11-15-新增)
   - 5.31 [漫画库（知识漫画，2026-11-23 新增）](#531-漫画库知识漫画2026-11-23-新增)
   - 5.32 [考纲漫画书（2026-11-24 新增）](#532-考纲漫画书2026-11-24-新增)
6. [后端 API 参考](#6-后端-api-参考)
   - 6.1 [学科计划 API](#61-学科计划-api)
   - 6.2 [认证 API](#62-认证-api)
   - 6.3 [管理后台 API](#63-管理后台-api)
   - 6.4 [对话 API](#64-对话-api)
   - 6.5 [小基语音助手 API](#65-小基语音助手-api)
   - 6.6 [智能体中心 API](#66-智能体中心-api)
   - 6.7 [词条本 API](#67-词条本-api)
   - 6.8 [通用响应规范与错误码](#68-通用响应规范与错误码)
   - 6.9 [社区私聊 API（2026-10-30 新增）](#69-社区私聊-api2026-10-30-新增)
   - 6.10 [上传任务与运行 API（2026-10-31 新增）](#610-上传任务与运行-api2026-10-31-新增)
   - 6.11 [漫画库 API（2026-11-23 新增）](#611-漫画库-api2026-11-23-新增)
   - 6.12 [考纲漫画书 API（2026-11-24 新增）](#612-考纲漫画书-api2026-11-24-新增)
7. [前端页面说明](#7-前端页面说明)
   - 7.1 [完整路由表](#71-完整路由表)
   - 7.2 [路由守卫逻辑](#72-路由守卫逻辑)
   - 7.3 [核心页面详解](#73-核心页面详解)
8. [数据库设计](#8-数据库设计)
   - 8.1 [ER 图（实体关系）](#81-er-图实体关系)
   - 8.2 [学科计划核心表 DDL](#82-学科计划核心表-ddl)
   - 8.3 [管理员系统表 DDL](#83-管理员系统表-ddl)
   - 8.4 [本地题库数据模型](#84-本地题库数据模型)
   - 8.5 [索引策略](#85-索引策略)
   - 8.6 [安全与信誉表（2026-10-15）](#86-安全与信誉表2026-10-15)
9. [认证与安全体系](#9-认证与安全体系)
   - 9.1 [认证架构](#91-认证架构)
   - 9.2 [JWT 双模验证流程](#92-jwt-双模验证流程)
   - 9.3 [三级角色鉴权](#93-三级角色鉴权)
   - 9.4 [微信 OAuth 接入（已移除）](#94-微信-oauth-接入2026-09-28-已整节移除)
   - 9.5 [速率限制（2026-10-15 重做）](#95-速率限制2026-10-15-重做)
   - 9.6 [真实 IP](#96-真实-ip2026-10-15)
   - 9.7 [安全事件](#97-安全事件2026-10-15)
   - 9.8 [信誉值](#98-信誉值2026-10-15)
   - 9.9 [内容可见性与先审后发](#99-内容可见性与先审后发2026-10-15)
   - 9.10 [安全包网关与生成审计](#910-安全包网关与生成审计2026-10-15)
   - 9.11 [AI 调用埋点：为什么打在客户端层](#911-ai-调用埋点为什么打在客户端层2026-10-16)
   - 9.12 [搜索词编码：ilike_term 与 ilike_term_params 的分工](#912-搜索词编码ilike_term-与-ilike_term_params-的分工)
10. [AI 集成](#10-ai-集成)
    - 10.1 [LLM 客户端](#101-llm-客户端)
    - 10.2 [AI 批改引擎](#102-ai-批改引擎)
    - 10.3 [AI 学习规划生成](#103-ai-学习规划生成)
    - 10.4 [题库批量生成](#104-题库批量生成)
11. [代码判题沙箱](#11-代码判题沙箱)
    - 11.1 [沙箱架构](#111-沙箱架构)
    - 11.2 [编译器发现与配置](#112-编译器发现与配置)
    - 11.3 [测试点评分系统](#113-测试点评分系统)
    - 11.4 [安全边界与限制](#114-安全边界与限制)
12. [管理后台](#12-管理后台)
    - 12.1 [功能全景](#121-功能全景)
    - 12.2 [安全中心（2026-10-15 新增）](#122-安全中心2026-10-15-新增)
    - 12.3 [审计日志系统](#123-审计日志系统)
    - 12.4 [题库管理 CRUD](#124-题库管理-crud)
13. [本地题库引擎](#13-本地题库引擎)
    - 13.1 [设计动机](#131-设计动机)
    - 13.2 [数据加载流程](#132-数据加载流程)
    - 13.3 [查询与筛选机制](#133-查询与筛选机制)
    - 13.4 [持久化与热更新](#134-持久化与热更新)
14. [设计规范与 UX 指南](#14-设计规范与-ux-指南)
    - 14.1 [视觉风格定义](#141-视觉风格定义)
    - 14.2 [动画与过渡规范](#142-动画与过渡规范)
    - 14.3 [组件设计原则](#143-组件设计原则)
    - 14.4 [响应式与可访问性](#144-响应式与可访问性)
    - 14.5 [⚠️ 导出与截图的现代颜色适配](#145--导出与截图的现代颜色适配)
15. [开发与运维](#15-开发与运维)
    - 15.1 [开发工作流](#151-开发工作流)
    - 15.2 [Git 分支策略](#152-git-分支策略)
    - 15.3 [故障排查指南](#153-故障排查指南)
16. [已知问题与解决方案](#16-已知问题与解决方案)
17. [微信小程序端](#17-微信小程序端)
    - 17.1 [端定位与技术栈](#171-端定位与技术栈)
    - 17.2 [导航形态](#172-导航形态与网页端对齐无底部-tabbar)
    - 17.3 [双主题系统](#173-双主题系统浅色--深色)
    - 17.4 [分类色板与页面色调](#174-分类色板与页面色调)
    - 17.5 [包体积与启动优化](#175-包体积与启动优化)
    - 17.6 [隐私接口与合规](#176-隐私接口与合规)
    - 17.7 [与网页端的有意差异](#177-与网页端的有意差异)
    - 17.8 [全量 token 化](#178-全量-token-化已完成)
    - 17.9 [已知未验证项](#179-已知未验证项截至-2026-09-18)
18. [桌面版（Tauri 壳）](#18-桌面版tauri-壳)
    - 18.1 [定位与技术栈](#181-定位与技术栈)
    - 18.2 [双窗口模型](#182-双窗口模型)
    - 18.3 [桌宠](#183-桌宠)
    - 18.4 [配置桥：为什么需要它](#184-配置桥为什么需要它)
    - 18.5 [ACL：Tauri v2 权限的两个坑](#185-acltauri-v2-权限的两个坑)
    - 18.6 [开发配置：tauri.dev.conf.json 是死文件](#186--开发配置tauridevconfjson-是死文件)
    - 18.7 [打包与发布](#187-打包与发布)
    - 18.8 [已知未验证项](#188-已知未验证项)
    - 18.9 [关闭行为：幽灵进程与「修复未编译」的教训](#189-关闭行为幽灵进程与修复未编译的教训2026-10-17)
19. [附录](#19-附录)
    - 19.1 [环境变量完整参考](#191-环境变量完整参考)
    - 19.2 [考纲配置规范](#192-考纲配置规范)
    - 19.3 [题目 JSON Schema](#193-题目-json-schema)
    - 19.4 [术语表](#194-术语表)

---

## 1. 系统概述

### 1.1 项目定位与设计理念

基智多智能体学习平台 (Jizhi Learn) 是一个**面向大学生和成人学习者的 AI 驱动学习平台**。系统的核心设计理念是：

> 以「考纲」(Syllabus) 为组织单元，将诊断摸底、AI 学习规划、每日刷题训练、AI 智能批改和知识点掌握度追踪串联为一个完整的备考闭环。

**三大设计原则**：

1. **本地优先 (Local-First)**：题库数据在服务启动时全量加载到 Python 内存，所有筛选、搜索、分页操作零网络延迟。代码判题优先使用本地编译器，不依赖外部 API。
2. **渐进式认证 (Graceful Auth)**：读操作端点不强制登录，Supabase 不可用时自动降级到自签 JWT。用户始终可以使用系统的核心浏览功能。
3. **考纲驱动 (Syllabus-Driven)**：所有功能（题库、诊断、计划、做题）均挂载在考纲之下。新增考试只需添加一个考纲配置 JSON 条目 + 题库 JSON 文件，无需改动代码。

### 1.2 核心能力矩阵

| 能力域 | 功能项 | 实现方式 | 成熟度 |
|--------|--------|----------|--------|
| **考纲管理** | 17 个标准化考纲，含维度/题型/真题/分数线配置 | `syllabi.json` 驱动 | ✅ 完善 |
| **题库引擎** | 16,889 题，11 种题型，内存索引，零延迟查询 | `local_question_bank.py` | ✅ 完善 |
| **诊断摸底** | 按考纲配置自动抽取组合题目，AI 评估水平 | DeepSeek 分析 | ✅ 完善 |
| **学习计划** | AI 根据诊断结果生成 N 天个性化备考计划 | DeepSeek GPT | ✅ 完善 |
| **每日任务** | 按计划天数分配题目，题目去重，题型均衡 | `bank_query + exclude_ids` | ✅ 完善 |
| **智能批改** | 客观题自动判对错，主观题（翻译/作文/编程）AI 批改 | 规则匹配 + DeepSeek | ✅ 完善 |
| **掌握度追踪** | EWMA 聚合算法，逐题更新知识点掌握分数 | `user_kp_mastery` 表 | ✅ 完善 |
| **错题本** | 跨考纲错题收集，随机取题练习，批量查询优化 | Supabase in() 聚合 | ✅ 完善 |
| **代码判题** | 编程题本地沙箱执行 + 测试点评分（AC/WA/TLE/RE） | 本地 subprocess + MinGW | ✅ 完善 |
| **认证系统** | 邮箱密码 + 邮箱验证码 + 小程序微信一键登录（自动建号） | Supabase Auth + 自签 JWT | ✅ 完善 |
| **管理后台** | 6 大管理模块 >20 个端点，三级角色 + 审计日志 | FastAPI + Supabase RLS | ✅ 完善 |
| **UI 设计** | 科幻毛玻璃风格 + 粒子网格背景 + 响应式 | Vue 3 + Pure CSS | ✅ 完善 |

### 1.3 适用场景

- 大学生备考英语四六级、考研、计算机等级考试
- 自学者准备雅思/托福/教资/公务员/法考/CPA
- ACM 选手刷算法题（带测试点评分）
- 教育机构搭建私有题库 + AI 辅助教学平台（可在此基础上二次开发）

---

## 2. 技术架构

### 2.1 总体架构图

```
                                    ┌──────────────────────────────┐
                                    │      用户浏览器 (SPA)         │
                                    │   localhost:5173 (开发)       │
                                    │   Vue 3 + Pinia + Axios      │
                                    └─────────────┬────────────────┘
                                                  │ HTTP/HTTPS
                                                  │ Authorization: Bearer <jwt>
                                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          FastAPI 后端 (Python 3.10+)                         │
│                        Uvicorn :8000 (dev) / :80 (prod)                      │
│                                                                             │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                         中间件层 (Middleware)                         │  │
│  │  ┌─────────────────┐ ┌──────────────────┐ ┌────────────────────────┐ │  │
│  │  │   CORS 中间件     │ │  auth_middleware  │ │  admin_middleware      │ │  │
│  │  │   允许 6 个域名    │ │  自签JWT/Supabase │ │  super_admin/admin/user│ │  │
│  │  │   * 方法 * 头     │ │  双重验证          │ │  三级角色鉴权           │ │  │
│  │  └─────────────────┘ └──────────────────┘ └────────────────────────┘ │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                        路由层 (15 个 Router)                          │  │
│  │  ┌─────────────┐ ┌────────────┐ ┌────────────┐ ┌──────────────────┐ │  │
│  │  │subject_plan  │ │    auth    │ │   admin    │ │  chat / career / │ │  │
│  │  │  ★ 主路由    │ │  邮箱/微信 │ │  管理后台  │ │  xiaoji / eval / │ │  │
│  │  │  19 个端点    │ │  18 个端点 │ │  22 个端点 │ │  community / ... │ │  │
│  │  └─────────────┘ └────────────┘ └────────────┘ └──────────────────┘ │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌──────────────────────┐   ┌────────────────────┐   ┌─────────────────┐   │
│  │  local_question_bank  │   │   services/         │   │   agents/       │   │
│  │  17 JSON → dict 内存  │   │   supabase.py       │   │   llm_client.py │   │
│  │  query / random /     │   │   REST API 封装     │   │  DeepSeek V4.1  │   │
│  │  add / delete / save  │   │   统一 headers/错误 │   │   60s timeout   │   │
│  └──────────────────────┘   └────────────────────┘   └─────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
          │                        │                          │
          │ 本地文件 I/O           │ HTTP REST                │ HTTP REST
          ▼                        ▼                          ▼
┌──────────────────┐  ┌──────────────────────┐  ┌────────────────────────────┐
│ backend/data/*.json│  │ Supabase (PostgreSQL) │  │    DeepSeek API            │
│ 17 题库 + 1 配置 │  │  • 用户认证 (Auth)    │  │    api.deepseek.com         │
│ ~21MB JSON 文件  │  │  • 关系数据 (REST)    │  │    model: deepseek-flash    │
│ 内存 dict + index │  │  • 文件存储 (Storage)  │  │    max_tokens: 8192         │
│ 启动时全量加载    │  │  • RLS 行级安全       │  │    timeout: 55s             │
└──────────────────┘  └──────────────────────┘  └────────────────────────────┘
```

### 2.2 技术栈分层详解

| 层 | 组件 | 版本 / 说明 |
|----|------|-------------|
| **运行时** | Python 3.10+ / Node.js 18+ | 后端 / 前端 |
| **Web 框架** | FastAPI 0.x + Uvicorn | 异步 ASGI，自动 OpenAPI 文档 |
| **前端框架** | Vue 3 (Composition API) + Vite 5 | `<script setup>` 语法，HMR |
| **状态管理** | Pinia 2.x | 5 个 Store (auth/theme/session/tools) |
| **路由** | Vue Router 4.x | History 模式，45+ 路由 |
| **HTTP 客户端** | Axios (前端) / httpx (后端) | 拦截器：401 → 自动登出 |
| **数据库** | Supabase (PostgreSQL 15) | REST API 风格交互，非直连 SQL |
| **认证** | PyJWT 2.x (HS256) + Supabase Auth | 双模融合验证 |
| **3D / 可视化** | Three.js r185 + ECharts 6 | 维度宇宙的 3D 场景；详情面板图表。已开 ACES tone mapping + antialias |
| **AI** | DeepSeek V4.1 Flash (OpenAI SDK) | `deepseek-flash`, 8K tokens，思考模式默认关；文本与识图同一模型 |
| **代码沙箱** | `subprocess.run()` + MinGW GCC/G++ + **仓库内置 OpenJDK 17** | 本地编译执行；Java 走 `backend/utils/jdk/`，不依赖系统安装 |
| **二维码** | ~~qrcode 7.x + Pillow~~ **2026-09-28 起不再需要** | 原用于微信扫码登录（该功能已移除） |
| **邮件** | 阿里云 DirectMail（SMTP SSL 465） | 验证码、反馈/举报/Q&A 管理员通知；发件人「基智」，HTML + 纯文本备用 |
| **语音** | 千问 TTS + 科大讯飞 ASR | 08-25 起 TTS 收编千问，讯飞只留 ASR |

### 2.3 关键设计决策

| 决策 | 原因 | 权衡 |
|------|------|------|
| **本地内存题库** | Supabase 每次查询走 HTTP，110 题查询需要网络往返，题库页面筛选慢 | 内存占用 ~50MB（17 文件），但查询零延迟 |
| **自签 JWT 双模认证** | Supabase 项目曾暂停导致全站 401，需要独立备用方案 | 需维护两套 token 校验逻辑，但高可用性有保障 |
| **代码沙箱本地化** | Piston 公共 API 于 2026-02 关闭，在线编译 API 被 GFW 屏蔽 | 需用户安装编译器，但无外部 API 依赖 |
| **Supabase REST API 交互** | 非直连 SQL —— 所有数据库操作通过 HTTP REST API | 简化了 Python 端连接管理，但每次操作一个 HTTP 往返 |
| **EWMA 掌握度算法** | 指数加权移动平均 (`0.7×旧 + 0.3×新`) 比简单平均更能反映最近水平变化 | 需要首次答题种子值 (70/30) |
| **DeepSeek 而非 OpenAI** | 中文出题质量好、价格低、API 国内可直连 | 偶有截断（~8K token 限制），需做 JSON 容错修复 |

---

## 3. 环境要求与安装部署

### 3.1 硬件与软件要求

| 项目 | 最低 | 推荐 |
|------|------|------|
| **操作系统** | Windows 10+ / macOS 12+ / Linux | Windows 11 / Ubuntu 22.04 |
| **内存** | 4GB RAM | 8GB+ (题库启动消耗 ~50MB) |
| **磁盘** | 500MB 空闲 | 2GB+ (题库 JSON 文件 ~21MB) |
| **Python** | 3.10 | 3.12+ |
| **Node.js** | 18 LTS | 20 LTS |
| **编译器(可选)** | — | winget MinGW-w64 (C/C++ 判题) |
| **JDK(可选)** | — | JDK 17+ (Java 判题) |

### 3.2 后端安装与配置

```bash
# 1. 克隆 / 进入项目
cd project1/backend

# 2. 创建虚拟环境 (推荐)
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
.venv\Scripts\activate      # Windows

# 3. 安装依赖
pip install -r requirements.txt
```

**`backend/requirements.txt` 完整清单**：
```
fastapi                 # Web 框架
uvicorn                 # ASGI 服务器
httpx                   # 异步 HTTP 客户端（调用 Supabase + 微信 API）
redis                   # 缓存（可选，当前未充分使用）
openai                  # DeepSeek API 客户端（OpenAI 兼容 SDK）
python-dotenv           # .env 环境变量加载
Pillow                  # 图片处理（头像压缩 + 二维码）
python-multipart        # 文件上传支持
pydantic                # 请求/响应模型校验
requests                # 同步 HTTP（xunfei_client）
PyJWT                   # 自签 JWT 签发与验证
qrcode                  # 遗留：网页微信扫码已于 2026-09-28 整条移除，已无消费方
```

**环境变量 (`.env`) 完整参考**：
```env
# ===== DeepSeek AI (必填) =====
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com

# ===== Supabase (必填) =====
SUPABASE_URL=https://xxxxxxxxxxxxxxx.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...        # anon / public key
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6... # service_role key (绕过 RLS)

# ===== 邮件通知（阿里云 DirectMail） =====
EMAIL_HOST=smtpdm.aliyun.com
EMAIL_PORT=465
EMAIL_USER=notice@jizhi-learn.com
EMAIL_PASSWORD=xxxxxxxxxxxxxxx    # DirectMail 发信密码（控制台设置）
EMAIL_RECEIVER=admin@example.com  # 数据库查询管理员失败时的兜底收件人
EMAIL_FROM_NAME=基智
EMAIL_REPLY_TO=admin@example.com
EMAIL_USE_SSL=1

# ===== 微信登录 (可选，公众号测试号免费获取) =====
# 获取地址: https://mp.weixin.qq.com/debug/cgi-bin/sandbox?t=sandbox/login
WECHAT_WEB_APPID=wxXXXXXXXXXXXXXXXX
WECHAT_WEB_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# ===== 微信小程序 (可选) =====
WECHAT_MP_APPID=wxXXXXXXXXXXXXXXXX
WECHAT_MP_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# ===== 自签 JWT =====
JWT_SECRET=your-production-secret-key-change-me
JWT_ALGORITHM=HS256
JWT_EXPIRE_HOURS=720           # 30 天

# ===== 网络地址 =====
FRONTEND_URL=http://localhost:5173
BACKEND_EXTERNAL_URL=http://192.168.1.100:80    # 后端外网地址（原用于微信 OAuth 回调；该功能已移除）

# ⚠️ 火山引擎 / 豆包（VOLC_* / ARK_API_KEY）**已整条移除**，代码里没有任何消费方。
#    2026-08-25「LLM 全量收编」之后主链路就走 DeepSeek + 阿里云千问了，
#    仅语音识别还留在讯飞（见下）。

# ===== 科大讯飞 (可选) =====
XUNFEI_APPID=...
XUNFEI_API_KEY=...
XUNFEI_API_SECRET=...
```

### 3.3 前端安装与配置

```bash
cd project1/frontend

# 安装依赖
npm install

# 开发模式启动
npm run dev
# → http://localhost:5173
```

**前端依赖**（`package.json` 关键项）：
- `vue` ^3.x — 框架
- `vue-router` ^4.x — 路由
- `pinia` ^2.x — 状态管理
- `axios` ^1.x — HTTP 请求
- `vite` ^5.x — 构建工具
- `@vitejs/plugin-vue` — Vue SFC 编译

### 3.4 数据库初始化

在 Supabase Dashboard → **SQL Editor** 中按顺序执行以下脚本：

```
步骤 1: backend/sql/subject_plan_tables.sql
        └── 创建 6 张学科计划核心表
            ├── cet4_questions       (已废弃 — 题库已转为本地 JSON)
            ├── subject_plans        (★ 活跃)
            ├── plan_daily_tasks     (★ 活跃)
            ├── diagnosis_results    (★ 活跃)
            ├── question_records     (⚠️ **近乎空表** —— 见下)
            └── user_kp_mastery     (★ 活跃)

> ⚠️ **`question_records` 不是「作答主表」，别被名字骗了。**（2026-10-16 核对）
>
> | 表 | 真库行数 | 谁在用 |
> |---|---|---|
> | **`questions`** | **470** | **真正活跃的那张** —— `chat.py` / `community/messages.py` / `community/xiaoji.py` / `daily_learn.py` 都读它取作答与逐题掌握度（`mastery_score` / `topic` / `is_mistake`） |
> | `question_records` | **7** | 只有 `admin.py` 的用户详情计数、`agent_center.py` 的效果指标在读 |
>
> 两张表名都像「作答记录」，实际写的是两张。**主面板当初那张「总做题数」卡就是栽在这上面** ——
> 它查 `question_records`，于是长期显示「7 道题」，看着像坏了、也说明不了任何事，
> 2026-10-16 已撤掉那张卡。
>
> 要用作答数据时**先确认是哪条链**：资源库链（AI 出题 → `questions`）还是
> 学科计划链（计划任务 → `question_records` + `user_kp_mastery`）。
> 详见技术报告里「两条闭环链」那一节。

步骤 2: backend/sql/admin_tables.sql
        └── 创建管理员系统表 + 扩展 profiles
            ├── ALTER profiles (is_admin, is_active)
            ├── user_feedback
            ├── user_qa
            ├── content_reports
            ├── system_announcements
            └── admin_audit_logs

步骤 3: backend/sql/add_wechat_columns.sql
        └── ALTER profiles ADD wechat_openid, wechat_unionid

步骤 4: backend/sql/add_announcement_image.sql
        └── ALTER system_announcements ADD image_url

步骤 5: backend/sql/grant_permissions.sql
        └── GRANT service_role 权限

步骤 6: backend/sql/exam_paper_records.sql
        └── 真题答卷记录表（交卷成绩 + 逐题结果 + AI 错因分析缓存）

步骤 7: backend/sql/migrate_plan_columns.sql
        └── subject_plans 补 syllabus_id 列 + plan_daily_tasks 补列

步骤 8: backend/sql/migrate_daily_learning.sql
        └── 计划三阶段 phase/讲解缓存 learning_content/难度/每日时长列

步骤 9: backend/sql/xiaoji_rls_policies.sql
        └── xiaoji_messages / xiaoji_config 表 RLS 放行策略（小基上下文记忆必需）
```

**⚠️ 上面只是最早期的那一批。** `backend/sql/` 下现在有 **34 份脚本**，之后陆续追加的按批次是：

| 批次 | 脚本 |
|---|---|
| 08-22 ~ 09-10 | `agent_center_tables` · `vocab_tables` · `xiaoji_call_logs` · `create_video_library` + 三个 `fix_video_*` · `fix_settings_tables` · `fix_user_theme` · `create_xiaoji_memory` · `fix_xiaoji_agent_column` |
| 09-29 ~ 09-30 | `user_shortcuts` · `exam_paper_records` + `grant_exam_paper_records` · **`admin_rework_20260930`** |
| 10-01 | `fix_records_nullable_plan` · `learning_plan_rework` · `user_video_pushes` |
| 10-07 ~ 10-08 | **`message_center_rework`** · **`notifications_drop_stale_type_check`** |
| **10-15** | **`security_center`** · **`reputation`** · **`content_review_queue`** · **`ai_generation_audit`** |

**🔑 怎么确认某份脚本在真库里跑过没有 —— 别问人，查表：**

- `notifications` 里**已经存在** `learning.daily_rec` / `learning.daily_summary` 两种新式类型
  → 说明 `notifications_drop_stale_type_check.sql` 跑过了。
  **约束在的话这些行根本写不进去，存在即证明约束已删** —— 比去查 `pg_constraint` 省事得多
  （PostgREST 也不暴露它）。
- `security_events` / `user_reputation` / `ai_generation_audit` 这些表**存不存在**，直接 `select 1` 试。
- 后台安全中心页面**报 502 时会指名是哪份 SQL**（`_fail` 的 `sql_file` 参数）——
  三块共用一个模块，报错文案指向对应的那一份，不会把人引错地方。

### 3.5 开发环境启动

```bash
# 终端 1 — 启动后端
cd project1/backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
# FastAPI 启动日志:
#   已加载 17 个考纲
#   [题库] cet4 (CET-4 英语四级): OK 已加载 1098 题
#   [题库] cet6 ... OK 已加载 1073 题
#   ...共 17 个考纲
#   [题库] 总计 17 个考纲题库，19338 道题目
#   Uvicorn running on http://0.0.0.0:8000

# 终端 2 — 启动前端
cd project1/frontend
npm run dev
# → http://localhost:5173

# 需要后端监听 80 端口时（原微信扫码登录用；该功能 2026-09-28 已移除）改用：
uvicorn main:app --reload --host 0.0.0.0 --port 80
```

**访问地址**：
- 前端页面: `http://localhost:5173`
- 后端 API 文档 (Swagger): `http://localhost:8000/docs`
- 后端 API 文档 (ReDoc): `http://localhost:8000/redoc`
- 健康检查: `http://localhost:8000/health`

### 3.6 生产环境部署

```bash
# === 后端部署 ===
# 方案 A: Gunicorn + Uvicorn Workers (Linux)
pip install gunicorn
gunicorn -w 4 -k uvicorn.workers.UvicornWorker backend.main:app \
    --bind 0.0.0.0:8000

# 方案 B: Docker 容器
# (Dockerfile 待补充)

# === 前端部署 ===
cd frontend
npm run build
# 产出: frontend/dist/
# 部署到 Nginx / Vercel / Netlify

# === Nginx 配置示例 ===
# server {
#     listen 80;
#     server_name jizhi-learn.com;
#     root /var/www/jizhi/dist;
#     index index.html;
#
#     location /api/ {
#         proxy_pass http://127.0.0.1:8000/;
#         proxy_set_header Host $host;
#         proxy_set_header X-Real-IP $remote_addr;
#     }
#
#     location / {
#         try_files $uri $uri/ /index.html;
#     }
# }
```

---

## 4. 项目结构与模块说明

### 4.1 完整目录树

```
project1/
├── .env                              # 后端环境变量 (不入 git)
├── .env.example                      # 环境变量模板
├── .gitignore                        # Git 忽略规则
├── requirements.txt                  # 外层 pip 引用 → `-r backend/requirements.txt`
├── docs/                             # ★ 全部项目文档（入口 docs/README.md）
│   ├── SYSTEM_MANUAL.md              # ★ 本文件
│   ├── PROJECT_LOG.md                # 开发日志
│   ├── PROJECT_SUMMARY.md            # 项目总结
│   ├── WORKFLOW_STANDARD.md          # 工作流程
│   ├── *_design.md / AGENT_AUDIT.md  # 专题设计
│   ├── 答辩口稿与预测问题.md / .pdf  # 对外材料
│   └── logs/                         # 每日流水
│
├── supabase_migration.sql            # Supabase DDL (v1, 通知/偏好)
├── supabase_migration_cet4.sql       # Supabase DDL (CET-4 学科计划 6 表)
│
├── backend/                          # ─────────── 后端源码 ───────────
│   ├── main.py                       # FastAPI 应用工厂：CORS + 15 路由注册
│   ├── config.py                     # Settings 类，读取所有环境变量
│   ├── local_question_bank.py        # ★ 本地题库引擎 (322行)
│   ├── logging_config.py             # 统一 logging 配置
│   ├── requirements.txt              # Python 依赖清单
│   │
│   ├── agents/                       # AI 代理层
│   │   ├── llm_client.py             # DeepSeek API 客户端
│   │   ├── evaluator.py              # AI 批改评估代理
│   │   ├── generator.py              # AI 内容生成代理
│   │   └── planner.py               # AI 学习规划代理
│   │
│   ├── routers/                      # 路由层 (16 个模块)
│   │   ├── subject_plan.py           # ★ 核心路由 (1245行, 19 端点)
│   │   ├── auth.py                   # 认证路由 (976行, 18 端点)
│   │   ├── admin.py                  # 管理后台路由 (1110行, 22 端点)
│   │   ├── career.py                 # 生涯规划模块
│   │   ├── chat.py                   # AI 对话 (按 intent 路由 / 流式)
│   │   ├── community/                # 社区模块 (子路由)
│   │   ├── evaluation.py             # 评估模块
│   │   ├── exam_papers.py            # 真题套卷路由 (列表/双模式/交卷/答卷生成计划)
│   │   ├── feedback.py               # 用户反馈
│   │   ├── learning_plan.py          # 学习计划 (旧版, 已基本被 subject_plan 取代)
│   │   ├── profile_card.py           # 个人画像 (维度宇宙星图)
│   │   ├── qa.py                     # 帮助中心 Q&A
│   │   ├── questions.py              # 题目管理 (旧版, Supabase 题目)
│   │   ├── tools.py                  # 工具集
│   │   ├── video.py                  # 视频模块
│   │   └── xiaoji.py                # 小基 AI 语音助手
│   │
│   ├── utils/                        # 工具层
│   │   ├── auth_middleware.py         # JWT 双模认证中间件
│   │   ├── admin_middleware.py        # 三级角色鉴权 + 审计日志写入
│   │   ├── code_runner.py            # ★ 代码沙箱 (334行)
│   │   ├── email.py                  # SMTP 邮件发送（阿里云 DirectMail；管理员通知模板）
│   │   ├── notification.py           # 站内通知
│   │   ├── rate_limit.py             # 内存速率限制（认证接口用）
│   │   ├── security_middleware.py    # 全局限流（纯 ASGI）
│   │   ├── security_log.py           # 安全事件记录
│   │   ├── client_ip.py              # 真实 IP（Nginx 后 request.client.host 恒为本机）
│   │   ├── reputation.py             # 信誉引擎
│   │   ├── reputation_gate.py        # 信誉 HTTP 闸口
│   │   ├── safety_gateway.py         # 安全包网关（AI 生成统一入口）
│   │   ├── ai_json.py                # 统一 JSON 解析
│   │   ├── gen_audit.py              # 生成审计写入
│   │   ├── sensitive_words.py        # 敏感词过滤（⚠️ 无本地词库，纯 LLM 判）
│   │   └── xunfei_client.py          # 科大讯飞语音客户端（仅 ASR）
│   │
│   ├── services/                     # 服务层
│   │   └── supabase.py               # ★ Supabase REST API 封装 (165行)
│   │
│   ├── data/                         # 数据文件 (~21MB)
│   │   ├── syllabi.json              # ★ 17 考纲配置
│   │   ├── cet4_questions.json, cet6_questions.json, ...
│   │   ├── grad_english_questions.json, grad_math_questions.json, ...
│   │   ├── ielts_questions.json, toefl_questions.json
│   │   ├── ncre2_*.json (3 文件)
│   │   ├── acm_icpc_questions.json
│   │   ├── mandarin_questions.json, teacher_cert_questions.json
│   │   ├── public_service_questions.json, judicial_questions.json
│   │   ├── cpa_questions.json
│   │   ├── algorithm_ds_questions.json
│   │   └── exam_papers/              # 12 套真题 JSON + 运行时 AI 仿真卷（分区+评分标准+解析）
│   │
│   ├── scripts/                      # 运维脚本
│   │   ├── seed_all_banks.py         # ★ 批量题库生成 (263行)
│   │   ├── check_progress.py         # 题库进度统计
│   │   ├── seed_cet4_questions.py    # CET-4 单独生成
│   │   ├── seed_local_bank.py        # 本地题库种子
│   │   └── seed_v2.py               # 早期种子脚本
│   │
│   ├── sql/                          # 数据库迁移
│   │   ├── subject_plan_tables.sql   # 学科计划 6 表
│   │   ├── admin_tables.sql          # 管理员 5 表 + profiles 扩展
│   │   ├── add_wechat_columns.sql    # profiles 加微信字段
│   │   ├── add_announcement_image.sql# 公告加图片字段
│   │   ├── grant_permissions.sql     # Supabase 权限
│   │   ├── exam_paper_records.sql    # 真题答卷记录表
│   │   ├── migrate_plan_columns.sql  # subject_plans/daily_tasks 补列
│   │   ├── migrate_daily_learning.sql# 阶段/讲解缓存/难度/时长列
│   │   └── xiaoji_rls_policies.sql   # 小基消息/配置表 RLS 放行策略
│   │
│   └── tests/                        # 测试 (待完善)
│
└── frontend/                         # ─────────── 前端源码 ───────────
    ├── index.html                    # HTML 入口
    ├── vite.config.js                # Vite 配置
    ├── package.json                  # npm 依赖 + 脚本
    │
    ├── public/
    │   └── assets/
    │       └── icons/
    │           └── sidebar/          # 侧边栏 PNG 图标（3D 风格，200×200）
    │                                # 2026-11-23：视频库/评估中心/智能体中心/词条本/设置/漫画库
    │                                # 六枚换为绿幕生成 + 抠图的 3D 图标
    │
    └── src/
        ├── App.vue                   # ★ 根组件 (主题背景 + 路由过渡)
        ├── main.js                   # 入口 (Pinia + Router 挂载)
        │
        ├── router/
        │   └── index.js              # ★ 路由注册 (45+ 路由 + 守卫)
        │
        ├── stores/                   # Pinia 状态
        │   ├── auth.js               # ★ 认证 (登录/注册/微信/JWT)
        │   ├── theme.js              # 主题切换 (暗色/亮色)
        │   ├── session.js            # 会话管理
        │   └── tools.js              # 工具状态
        │
        ├── api/                      # API 调用层
        │   ├── auth.js               # 认证 API (邮箱 + 微信)
        │   ├── subjectPlan.js        # ★ 学科计划 API (17 个函数)
        │   ├── admin.js              # 管理后台 API
        │   ├── career.js             # 生涯 API
        │   ├── chat.js               # 对话 API
        │   ├── community.js          # 社区 API
        │   ├── learningPlan.js       # 学习计划 API (旧版)
        │   ├── profileCard.js        # 个人画像 API
        │   ├── questions.js          # 题目 API
        │   ├── tools.js, video.js    # 工具/视频 API
        │   ├── upload.js             # 文件上传 API
        │   └── xiaoji.js             # 小基 API
        │
        ├── utils/                    # 前端工具
        │   ├── request.js            # ★ Axios 实例 (401 拦截 → 登出)
        │   ├── questionLabels.js     # ★ 题型标签 (11 种类型 + 分类映射)
        │   ├── constants.js          # 常量 (后端地址/题型/段位；BG_MAP 已随背景图体系移除)
        │   ├── storage.js            # localStorage 封装
        │   ├── procedural.js         # 程序化生成基础件：3D 值噪声 / fBm / 脊状噪声 / 色彩转换 / 画布
        │   ├── planetTexture.js      # 九颗行星的程序化地表（6 生成器 × 9 配方）+ 云层 + 光环
        │   ├── blackHole.js          # 中央黑洞（事件视界 + 光子环 + 吸积盘）+ 星尘粒子系统
        │   ├── appearanceCode.js     # 外观码：主题配置的编解码与分享
        │   ├── pageMeta.js           # ★ 全站页面命名册 —— 搜索与功能树的**唯一数据源**（见 5.19）
        │   ├── mockAgents.js         # 智能体中心的演示数据
        │   ├── videoLib.js           # 视频库数据访问
        │   ├── videoRender.js        # 视频渲染管线
        │   └── videoExport.js        # 视频导出
        │
        ├── views/                    # 页面组件
        │   ├── SyllabusHub.vue       # ★ 考纲列表 (搜索/筛选/收藏)
        │   ├── SyllabusDetail.vue    # ★ 考纲详情 (5 Tab 总控台 + AI 出卷, 55K)
        │   ├── SubjectPractice.vue   # ★ 做题页 (编程 OJ 分栏, 43K)
        │   ├── ExamPaper.vue         # 真题/仿真卷 (做题/解析双模式 + 讲评视频)
        │   ├── Settings.vue          # 统一设置中心 (8 大模块)
        │   ├── XiaojiSearch.vue      # 小基搜索页 (实时模糊+历史+定位高亮)
        │   ├── Login.vue             # 登录页 (三栏 Tab；扫码面板已移除, 21K)
        │   ├── Landing.vue           # 落地页
        │   ├── Home.vue              # 首页
        │   ├── Profile.vue           # 个人中心 (信息展示页: 账号/学习画像/跳设置)
                │   ├── ProfileCard.vue       # 个人画像「维度宇宙」：程序化星球 + 中央黑洞 + 详情面板
        │   ├── EvaluationCenter.vue  # 评估中心 (3 竖排卡片, 5.6K)
        │   ├── EvaluationReport.vue  # 评估报告
        │   ├── EvaluationTable.vue   # 评估表
        │   ├── DoQuestion.vue        # 做题页 (旧版)
        │   ├── Career.vue            # 生涯规划
        │   ├── CareerAchievements.vue# 生涯成就
        │   ├── CareerRank.vue        # 排行榜
        │   ├── CareerTasks.vue       # 生涯任务
        │   ├── LearningPlan.vue      # 学习计划
        │   ├── PlanDetail.vue        # 计划详情
        │   ├── PlanPreview.vue       # 计划预览
        │   ├── MasteryBoard.vue      # 掌握度看板
        │   ├── Community.vue         # 社区 (子路由容器)
        │   ├── ApiCenter.vue         # API 中心
        │   ├── OpenSource.vue        # 开源项目
        │   ├── Onboarding.vue        # 新用户引导
        │   ├── AnimationDemo.vue     # 动画演示
        │   └── admin/                # 管理后台页面
        │       ├── AdminLayout.vue   # 管理后台布局
        │       ├── AdminDashboard.vue# 仪表盘
        │       ├── AdminUsers.vue    # 用户管理
        │       ├── AdminQuestions.vue# 题库管理
        │       ├── AdminReports.vue  # 内容审核 (3 Tab)
        │       ├── AdminAnnouncements.vue # 公告管理
        │       └── AdminLogs.vue     # 操作日志
        │
        └── components/               # 通用组件
            ├── Sidebar.vue           # ★ App 图标网格侧边栏 (54K)
            ├── AppLayout.vue         # 全局布局 (毛玻璃 + 淡彩流光)
            ├── QAPage.vue            # ★ 帮助中心 (7 分类 29 FAQ, 36K)
            ├── MessageCenter.vue     # 消息中心（Tab/配色/跳转全由 /messages/registry 推导）
            ├── ChatArea.vue          # AI 对话区
            ├── CareerSidebar.vue     # 生涯模块侧边栏
            ├── XiaojiCall.vue        # 小基 AI 语音通话
            ├── XiaojiSettings.vue    # 小基设置
            ├── LoadingSpinner.vue    # 加载动画
            ├── GenerateForm.vue      # 题目生成表单
            ├── GenerationHistory.vue # 生成历史
            ├── MistakeBook.vue       # 错题本组件
            ├── QuestionSets.vue      # 题目集管理
            ├── BubbleBackground.vue  # 气泡背景
            ├── WaterBackground.vue   # 水纹背景
            └── community/            # 社区组件 (8 个)
```

### 4.2 后端模块职责

> ⚠️ 下面的行数是**写的当时的量级**，代码一直在长，别拿它当准数（要看行数直接 `wc -l`）。
> 这份表的价值在"某个职责归哪个文件"，不在数字。

| 模块 | 职责 | 行数 |
|------|------|------|
| `local_question_bank.py` | 启动时加载 17 JSON → dict 内存；提供 query/random/get_by_ids/add/delete/save；支持跨考纲搜索 | 322 |
| `subject_plan.py` | 核心业务路由：考纲/题库/诊断/计划/每日任务/做题/掌握度/错题/代码判题 | 1,245 |
| `auth.py` | 邮箱验证码注册/登录 + 小程序微信一键登录（自动建号）+ 补邮箱密码 + 个人资料 CRUD | 976 |
| `admin.py` | 仪表盘/用户管理/内容审核/题库 CRUD/公告/日志/系统设置 | 1,110 |
| `code_runner.py` | Python subprocess + MinGW 编译器查找 + C/C++/Java 编译执行 + 测试判断 | 334 |
| `supabase.py` | Supabase REST API 服务层：统一 headers/URL 拼接/CRUD 兼容接口 | 165 |
| `auth_middleware.py` | 自签 JWT 验证 → Supabase 验证 → 返回 user_id | 79 |
| `admin_middleware.py` | 查 profiles.role → 三级角色鉴权 + `write_audit_log()` 非阻塞写入 | 96 |
| `llm_client.py` | OpenAI SDK → DeepSeek API: `call_llm()` 非流式 + `call_llm_stream()` 流式 | 45 |
| `seed_all_banks.py` | 读 syllabi.json → 算差值 → 按维度/题型批量生成 → 括号计数法提取 JSON → 修复截断 → 持久化 | 263 |

**安全与风控（2026-10-15 新增）**

| 模块 | 职责 |
|------|------|
| `utils/client_ip.py` | 真实 IP —— 线上是 `客户端→Nginx→127.0.0.1:8000`，`request.client.host` **恒为 127.0.0.1** |
| `utils/security_log.py` | 事件记录 —— 内存队列 + 后台消费者（**不阻塞 / 不静默 / 不无限增长**） |
| `utils/security_middleware.py` | 全局限流 —— **纯 ASGI，不用 `BaseHTTPMiddleware`**（会干扰 SSE 流式） |
| `utils/reputation.py` | 信誉引擎 —— CAS 防丢更新 / 读失败 fail-open / **规则全读表** |
| `utils/reputation_gate.py` | 信誉 HTTP 闸口 —— `ai_quota_gate` / `require_can_publish` 等 FastAPI 依赖 |
| `utils/safety_gateway.py` | 安全包网关 —— AI 生成的统一入口（准入→入闸→生成→出闸→记录） |
| `utils/ai_json.py` | 统一 JSON 解析 —— 替掉全仓 10 个各写各的抠 JSON 函数 |
| `utils/gen_audit.py` | 生成审计写入 —— **直接 await，不走队列**（理由见 9.10） |
| `routers/admin_security.py` | 后台安全中心 —— **三块共用一个前缀**：事件 / 信誉 / 生成审计 |
| `routers/admin_content_review.py` | 待审队列 —— 列表 + 统计 + 处置 |

### 4.3 前端模块职责

| 模块 | 职责 | 行数 |
|------|------|------|
| `Sidebar.vue` | 3 列 App 图标网格 + 工具面板 + 对话面板；毛玻璃 + 淡彩流光背景 | 1,159 |
| `SyllabusDetail.vue` | 5 Tab 总控台：概览/题库/每日/知识/错题；题目状态颜色条；诊断按钮；「AI 出卷」；删除计划 | 1,356 |
| `SubjectPractice.vue` | 做题引擎：11 种题型渲染；编程题 OJ 左右分栏；倒计时；语言选择持久化 | 1,052 |
| `Login.vue` | 三栏 Tab（用户/管理员/注册）。**微信扫码面板 2026-09-28 已移除** | 529 |
| `QAPage.vue` | 7 分类 29 FAQ；搜索过滤；跳转按钮 | 921 |
| `request.js` | Axios 实例：baseURL + 60s timeout + Bearer token 注入 + 401 → 自动登出 | 46 |
| `questionLabels.js` | 11 种题型中文标签；从 syllabus.dimensions 动态构建 category→name 映射；题型判断工具 | 122 |
| `auth.js` (store) | 登录/注册/账号状态/补邮箱密码/偏好更新/首次引导判断 | 222 |
| `ExamPaper.vue` | 真题/AI 仿真卷：做题模式（计时+分区导航+交卷出分）/ 解析模式（历史答案+正确率+AI 错因分析）；交卷后可生成考卷讲评视频 | 🆕 |
| `Settings.vue` | 统一设置中心：8 模块（个人信息/学习偏好/外观/隐私/通知/账号安全/AI 与 API/关于） | 969 |
| `XiaojiSearch.vue` | 小基搜索页：防抖 350ms 实时模糊搜索 + 抖音风搜索历史 + 跳回定位高亮 | 🆕 |
| `Profile.vue` | 个人中心（信息展示页）：账号信息只读 + 学习画像 + 退出登录 + 跳设置 | 重写 |
| `procedural.js` | 程序化生成基础件：3D 值噪声 / fBm / 脊状噪声 / HSL 色彩转换 / ImageData 画布。行星与黑洞共用一份 | 🆕 |
| `planetTexture.js` | 九颗行星的程序化地表（terran/gas/ice/rock/lava/ocean 六生成器 × 9 配方）+ 云层贴图 + 光环贴图。球面方向采 3D 噪声，无接缝无极点挤压 | 🆕 |
| `blackHole.js` | 中央黑洞三部件（事件视界 / 光子环 billboard / 吸积盘）+ `createStardust()` 星尘粒子系统 | 🆕 |
| `ProfileCard.vue` | 维度宇宙主页面：3D 黑洞星系 + 九维详情面板（ECharts）+ 进出场转场 | 重写 |

---

## 5. 核心业务模块

### 5.1 学科计划系统

> 考纲驱动的备考主线：选考纲 → 摸底诊断 → 生成三阶段计划 → 每日任务 → 真题冲刺。
> 数据落 `subject_plans` / `plan_daily_tasks` / `question_records` / `user_kp_mastery`。

#### 5.1.1 业务流程全景

```
用户旅程（完整闭环）
═════════════════════════════════════════════════════════════════════════

  ① 进入考纲列表           ② 浏览考纲详情             ③ 诊断摸底
  SyllabusHub.vue          SyllabusDetail.vue         → start_diagnosis
  ┌──────────────┐        ┌──────────────────┐       ┌──────────────┐
  │ 17 个考纲卡片 │  ────→ │「概览」Tab        │ ────→ │ 随机抽取 ~14题│
  │ 搜索 + 筛选   │        │  考试介绍+适合人群 │       │ 按 diagnosis_ │
  │ 收藏          │        │「题库」Tab         │       │ config 配置   │
  └──────────────┘        │  16,889 题浏览     │       └──────┬───────┘
                          └──────────────────┘              │
                                                            │ 提交答案
                                                            ▼
  ④ AI 批改 → 生成计划    ⑤ 每日任务                ⑥ 做题页
  submit_diagnosis         get_today_tasks            SubjectPractice.vue
  ┌──────────────┐        ┌──────────────────┐       ┌──────────────┐
  │ 客观题: 自动判 │        │ 按 day_number     │ ────→ │ ⏱ 正向计时   │
  │ 主观题: AI 批 │        │ 获取当天任务       │       │ 题目面板+答案  │
  │               │        │ 排除已做ID         │       │ 编程: OJ分栏   │
  │ DeepSeek 生成 │        │ 随机取题(去重)     │       │ ▶运行+提交    │
  │ N天备考计划    │        └──────────────────┘       └──────┬───────┘
  │               │                                         │
  │ 写入 Supabase │                                         │ 提交
  │ subject_plans │                                         ▼
  │ daily_tasks   │        ⑦ AI 批改                    ⑧ 掌握度更新
  └──────────────┘        ┌──────────────────┐       ┌──────────────┐
                          │ 客观题: 规则匹配  │       │ EWMA 算法:    │
                          │   choice/fill    │       │ new = old×0.7 │
                          │   /cloze/calc    │       │ + result×0.3  │
                          │                  │       │               │
                          │ 主观题: DeepSeek │       │ INSERT 或     │
                          │   translation/   │       │ UPDATE 聚合   │
                          │   essay/program  │       └──────────────┘
                          │   ming/analysis  │
                          └──────────────────┘

  ⑨ 学习追踪（持续）
  ┌──────────────────────────────────────────────────────────────┐
  │ 「知识」Tab → 知识点掌握度列表      GET /plans/{id}/mastery   │
  │ 「错题」Tab → 错题本 + 随机练习     GET /plans/{id}/mistakes  │
  │ 「题库」Tab → 题目颜色条状态         红<40%薄弱 / 黄40-60% / 绿>60%│
  │ 「总错题」  → 跨考纲随机错题练习    GET /mistakes/practice    │
  └──────────────────────────────────────────────────────────────┘
```

### 5.1.2 考纲体系

每个考纲由 `backend/data/syllabi.json` 中的一个 JSON 对象定义，17 个考纲共用一个数据结构：

```json
{
  "id": "cet4",                           // 唯一标识，用于路由、文件名
  "name": "CET-4 英语四级",               // 显示名
  "abbr": "C4",                           // 缩写 (考纲卡片图标)
  "color": "#409eff",                     // 主题色 (考纲卡片 + 详情页)
  "description": "...",                   // 一句话描述
  "intro": "...",                         // 长介绍 (概览 Tab)
  "suitable_for": "...",                  // 适合人群
  "max_score": 710,                       // 满分
  "pass_score": 425,                      // 及格线
  "target_count": 1000,                   // 目标题量
  "question_bank": "cet4_questions.json", // 题库文件名
  "question_types": [...],                // 全部题型
  "question_types_enabled": [...],        // 可用题型 (排除 听力等)
  "languages": ["python"],                // 编程语言限制

  "dimensions": [                         // 考察维度
    {
      "name": "词汇",                     // 中文显示名
      "category": "vocabulary",           // 机器标识 (匹配题目的 category 字段)
      "count": 98,                        // 题目数 (用于概览展示)
      "grey": false                       // 灰色占位 (听力等不可用维度)
    }
  ],

  "diagnosis_config": [                   // 诊断题目抽取规则
    {
      "category": "vocabulary",           // 匹配维度
      "sub": "高频核心词",                // 知识点子分类
      "type": "choice",                   // 题型
      "count": 3                          // 抽取数量
    }
  ],

  "exam_papers": [                        // 真题套卷 (12 套真题，见 5.1.7)
    { "name": "2024年6月真题", "file": "cet4_2024_06.json", "available_score": 568 }
  ]
}
```

**考纲数量与题量统计**：

| ID | 名称 | 题目数 | 目标 | 完成 | 题型数 | 维度数 |
|----|------|--------|------|------|--------|--------|
| cet4 | CET-4 | 1,098 | 1,000 | 110% ✅ | 8 | 6 |
| cet6 | CET-6 | 1,073 | 1,000 | 107% ✅ | 8 | 6 |
| grad-english | 考研英语 | 819 | 800 | 102% ✅ | 8 | 6 |
| ielts | 雅思 | 1,020 | 1,000 | 102% ✅ | 8 | 5 |
| toefl | 托福 | 1,019 | 1,000 | 102% ✅ | 8 | 5 |
| grad-math | 考研数学 | 1,209 | 1,200 | 101% ✅ | 6 | 4 |
| grad-politics | 考研政治 | 1,523 | 1,500 | 102% ✅ | 6 | 5 |
| ncre2-python | 计算机二级 Python | 1,017 | 1,000 | 102% ✅ | 3 | 6 |
| ncre2-c | 计算机二级 C | 818 | 800 | 102% ✅ | 3 | 6 |
| ncre2-office | 计算机二级 Office | 1,014 | 1,000 | 101% ✅ | 3 | 4 |
| acm-icpc | ACM-ICPC | 529 | 500 | 106% ✅ | 1 | 6 |
| mandarin | 普通话 | 595 | 600 | 99% 🟡 | 5 | 4 |
| teacher-cert | 教资 | 789 | 800 | 99% 🟡 | 7 | 4 |
| public-service | 公务员 | 1,769 | 2,000 | 88% 🟡 | 5 | 5 |
| judicial | 法考 | 1,090 | 1,500 | 73% 🟡 | 5 | 6 |
| cpa | CPA | 644 | 1,200 | 54% 🔴 | 5 | 7 |
| algorithm-ds | 算法与数据结构 | 863 | 2,000 | 43% 🔴 | 1 | 7 |
| **合计** | | **16,889** | **18,900** | **89%** | | |

### 5.1.3 诊断摸底流程

```
┌─ 前端 ─────────────────────────── ┌─ 后端 ───────────────────────────┐
                                    │
  点击「诊断摸底」按钮               │
  ↓                                 │
  GET /syllabi/{id}/diagnosis/start │
  ─────────────────────────────────→│  1. 读取 syllabi.json 的
                                    │     diagnosis_config[]
                                    │  2. 逐条调用 bank_query()
                                    │     category + sub + type
                                    │     + count + random_order
                                    │  3. 合并所有抽取题目
                                    │  4. random.shuffle()
  ←── { questions: [...14题],       │
         dimensions: [...] }        │
                                    │
  用户逐题作答 (答案 + 用时)        │
  ↓                                 │
  POST /{id}/diagnosis/submit       │
  ─────────────────────────────────→│  1. 查已有活跃计划 → already_exists
  { user_id, answers: [            │     (防重复创建)
    { question_id, user_answer,    │  2. 按 ID 精确取题 → q_map
      time_spent }, ...],          │  3. 逐题判对错 (_check_answer)
    preferences: {                 │     → correct_count
      goal_score, period_days,     │  4. 构建 AI prompt
      daily_minutes }              │     - 考纲名称/维度/题型
  }                                 │     - 目标分数/天数/分钟
                                    │     - 诊断详情(含对错)
   ←── { plan_id, plan_name,       │  5. call_llm(t=0.7) → 解析 JSON
         accuracy: 57,             │  6. 写入 Supabase:
         already_exists: false }   │     - subject_plans (1 行)
                                    │     - diagnosis_results (1 行)
                                    │     - plan_daily_tasks (N 行)
                                    │  7. 返回 plan_id
```

**防重复计划**：`submit_diagnosis()` 第一步即调用 `_get_user_plan(syllabus_id, user_id)` 检查是否已有非归档计划。若存在则直接返回已有 `plan_id`，前端展示已有计划而不创建新计划。

### 5.1.4 每日任务与做题流程

```
后端 get_today_tasks() 关键逻辑：
─────────────────────────────────────────────────────────────
1. 查计划 → 计算 day_number = (today - created_at).days + 1
           → day_number = clamp(1, day_number, period_days)

2. 查 plan_daily_tasks WHERE day_number = 当前天数
   → 返回该天的任务列表 (不含具体题目)

3. 获取已做题目ID: _get_done_ids(plan_id, user_id)
   → SELECT question_id FROM question_records WHERE plan_id=... AND user_id=...

4. 为每个任务分配题目:
   used_ids = set(done_ids)  // 初始排除所有已做题目
   for task in tasks:
       questions = bank_query(
           syllabus_id=sid,
           category=task.category,
           question_type=task.question_type,
           limit=task.question_count,
           random_order=True,
           exclude_ids=used_ids    // ← 排除已做 + 已分配给前面任务
       )
       for q in questions:
           used_ids.add(q.id)      // ← 累计，防止后续任务重复
```

**题目去重保证**：同一天的不同任务不会分配到相同题目；同一用户已做过的题目不会被再次分配。

### 5.1.5 知识点掌握度算法

**EWMA (指数加权移动平均)**：

```
IF 首次答题该知识点:
    mastery_score = 70.0  (答对) 或 30.0  (答错)
    total_count = 1
    correct_count = 1 或 0

ELSE (已有记录):
    total_count += 1
    correct_count += (1 if 答对 else 0)
    mastery_score = mastery_score × 0.7 + (100 if 答对 else 0) × 0.3
    // EWMA: 历史占 70%，最近一次占 30%
    // 例: 80 → 答对 → 80×0.7 + 100×0.3 = 86
    //     80 → 答错 → 80×0.7 + 0×0.3   = 56
```

算法位于 `submit_answer()` (subject_plan.py 行 862-904)：

```python
# 查询是否已有该知识点的掌握度记录
existing = await client.get(lookup_url, headers=headers)

if existing:
    row = existing[0]
    total_count = (row.get("total_count") or 0) + 1
    correct_count = (row.get("correct_count") or 0) + (1 if is_correct else 0)
    old_score = row.get("mastery_score") or 50
    new_score = round(old_score * 0.7 + (100 if is_correct else 0) * 0.3, 1)
    await client.patch(patch_url, headers=headers, json={...})
else:
    # 首次 INSERT
    await client.post(..., json={
        "mastery_score": 70.0 if is_correct else 30.0,
        "total_count": 1, ...
    })
```

### 5.1.6 错题本机制

```
单计划错题: GET /plans/{id}/mistakes
  → SELECT question_records WHERE is_correct=false + plan_id + user_id
  → 提取 question_id 列表
  → bank_get_by_ids(sid, ids) 从本地题库查题目详情
  → 返回 { mistakes: [{...record, question: {...}}] }

跨计划错题总览: GET /mistakes/overview
  → 查该用户所有 is_correct=false 记录
  → 用 Counter 统计每道题答错次数
  → 返回 { total_mistakes: N, unique_questions: M }

跨计划随机练习: GET /mistakes/practice
  → 查所有错题记录 → 按 plan_id 分组
  → 批量查询 plan_id → syllabus_id 映射 (单次 Supabase in() 查询)
  → 跨考纲 bank_get_by_ids() 查题目
  → random.shuffle() → 返回 limit 题
```

**N+1 优化**：跨考纲错题练习中，所有 plan_id 用 `in.()` 语法一次查询获取 syllabus_id 映射，避免了逐个请求。

---

### 5.1.7 真题套卷系统（ExamPaper）

**数据**：`backend/data/exam_papers/` 12 套真题 JSON（卷面分区 sections + 评分标准 grading_rubric + 中文解析 + ai_analysis_hint）。CET-4/6 跳过听力（缺音频）、二级 Office 仅选择题、二级 Python/C 与行测为精选卷；雅思/托福因版权保护未收录，用 AI 仿真卷补齐并明确标注。

**AI 仿真卷（2026-11-15）**：考纲页「AI 出卷」创建真实 `exam_gen` run，从本地题库组一份 100 分仿真卷（`paper_type=simulation`、只考客观选择题），写 `data/exam_papers/` 并合并进考纲套卷列表；与真题共用同一套做题/交卷/解析链路。DAG、校验与预算见 5.28.9。生成卷不冒充真题，`source_question_id` 保留题源回溯。

**双模式**（`/subject-plan/:syllabusId/exam/:paperId`）：
- **做题模式**：计时器 + 分区导航 + 交卷弹窗（总分 + 分区得分）
- **解析模式**：做过 → 你的答案/正确率/解析/AI 批改反馈/AI 错因分析；没做过 → 标准答案 + 提示"先做题才能获得 AI 个性化批改"

**交卷链路**：客观题自动判 + 主观题 AI 批改（按 grading_rubric）→ **先保存** `exam_paper_records`，再按 `record_id` 创建 `exam_analysis` run（每批 5 题，输出错因/正确思路/学习建议）→ 写回 `question_results`，解析模式秒开不重复烧 AI。旧「后台异步改内存」实现已于 2026-11-14 移除，详见 5.28.8。

**考卷讲评视频（2026-11-15）**：交卷结果弹窗「生成考卷讲解视频」创建 `exam_video` run，按本次 `record_id` 读卷面 + 作答，生成 4–6 节讲评脚本，分数/百分比/题号必须回溯证据，再经千问 TTS 合成写入 `video_library`（`angle=walkthrough`），完成后跳 `/video/{id}`。详见 5.28.10。

**备考计划双通道**（考纲详情「生成备考计划」弹窗）：
```
通道一：摸底生成 — 诊断答题 → AI 评估 → 生成计划
通道二：答卷生成 — 已完成真题卷 → AI 分析错题 → 生成计划（未完成卷灰色禁用）
```
答卷通道 AI 只能从考纲真实维度/题型列表选题 → 任务带 category+question_type+question_count 可被 bank_query 查到真实题目；三阶段设计（基础期易/强化期中/冲刺期综合）+ fallback 兜底。

**每日学习闭环**：每日任务卡片 → 📖 学习讲解（AI 按本日题目实时生成，首次后缓存 learning_content）/ ✏️ 去练习（带真实题目）/ 🎬 知识点讲解视频（自营视频库，2026-09-04 上线，见 5.16）。阶段标签：基础绿/强化橙/冲刺红。

**API**（`backend/routers/exam_papers.py`）：`GET /syllabi/{id}/exam-papers`、`GET /exam-papers/{paper_id}?mode=`、`POST /exam-papers/{paper_id}/submit`、`POST /exam-papers/{paper_id}/generate-plan`。

> **Flutter 迁移（2026-12-07）**：App 考纲概览新增「真题套卷」卡，数据来自 `GET /subject-plan/syllabi/{id}` 的 `exam_papers`；每套显示题量 / 卷面 / 可练分数与真题/仿真标签，`grey=true` 灰掉标「即将上线」。点击可选练习模式 / 解析模式后进 `PaperExamPage`。`has_question_bank=true` 时卡片右上角有「AI 出卷」：创建 `exam_gen` run（`mode=team`、`input={syllabus_id, count:20}`），2.5s 轮询并在卡内显示阶段 / 进度，120 次超时、连续 5 次失败停止；完成后按 `output.paper_id` 静默刷新套卷列表（离页取消轮询，run 继续）。掌握度 Tab 的「攻克」同时改为按 `category / sub_category` 从题库随机抽 10 道（`random_order=true`、`limit=50`）直接进做题页，与网页端 `goMasteryDrill()` 同口径。

### 5.2 AI 对话系统


基智内置两套 AI 对话系统，分别覆盖生产力场景和陪伴场景。

#### 5.2.1 主对话系统（ChatArea）—— 多智能体主对话

位于首页 `/home`。用户发送消息后，系统自动进行**意图识别**，将请求路由到对应的专业 Agent。

**意图识别（关键词单轨）**：

```
前端关键词匹配 → 匹配"规划/计划/安排"→plan
               → 匹配"生成/出题/题目"→generate
               → 匹配"评估/评价/批改"→evaluate
               → 默认 → chat
```

> 原「双轨策略」的优先级 1（`POST /chat/detect-intent` AI 分类）已于 2026-09-11 **连同端点整体删除**（全站零引用）。现在只剩关键词这一条路径，没有再往模型层兜底。

**四 Agent 路由**：

| 意图 | Agent | 图标 | 调用的后端函数 | 功能 |
|------|-------|------|---------------|------|
| `plan` | 规划 Agent | 📋 | `plan_with_history_stream()` | 根据用户画像+历史生成 N 天备考计划 |
| `generate` | 生成 Agent | 📖 | `generate_with_history_stream()` | AI 出题，按知识点/难度生成题目 |
| `evaluate` | 评估 Agent | 🔍 | `evaluate_with_history_stream()` | 批改主观题，给出评分+反馈 |
| `chat` | 对话 Agent | 💬 | `call_llm_stream()` + 个性化 system prompt | 通用问答，注入用户学习阶段/强弱知识点 |

**流式响应流水线**：

```
1. 用户输入 → 前端关键词匹配 → 确定 intent
2. 显示 "📋 Calling Plan Agent" 动画 (1 秒)
3. POST /chat/send { messages, intent, user_id, temperature }
   → 后端路由到对应 Agent → StreamingResponse (text/event-stream)
4. 前端 ReadableStream 逐块读取 → 打字机效果实时渲染
5. 完成 → "✅ Plan Agent Complete"
6. 后处理:
   - 首次对话 → /chat/title 生成标题 (≤20字)
   - generate 意图 → /chat/summary 提取摘要 → /chat/log 保存学习日志
   - 所有意图 → recordAction() 写入学程系统
```

**个性化系统提示**：

每次对话前从 Supabase 拉取用户画像并注入 system prompt：
- 学习阶段 (`learning_stage`) / 年级 (`grade`) / 专业 (`major`)
- 学习目标 (`learning_goal`) / 难度偏好 (`difficulty_preference`)
- 学习风格 (`learning_style`) / 每日学习时长 (`daily_study_time`)
- 弱知识点 TOP5 / 强知识点 TOP5
- 反幻觉规则（不确定时明确说"不确定"）

**会话管理（sessionStore）**：

- 存储：Pinia + `localStorage` (key: `jizhi-sessions`)
- 结构：`{ sessions: [{id, title, messages, createdAt}], currentSessionId }`
- 操作：新建 / 切换 / 删除 / 重命名（AI 生成标题）
- 限制：仅保存最近 20 条消息作为历史上下文发送

**API 端点（/chat 前缀）**：

| 端点 | 方法 | 说明 |
|------|------|------|
| `/chat/send` | POST | 流式对话主端点，按意图路由到对应 Agent |
| `/chat/title` | POST | 从首轮对话生成标题（≤20 字） |
| `/chat/summary` | POST | 从 AI 回复提取摘要标签（≤15 字） |
| `/chat/log` | POST | 保存摘要到 Supabase learning_logs |
| `/chat/vision` | POST | 多模态图片理解（DeepSeek V4.1 Flash 原生多模态，09-10 切换，流式 SSE 解析） |
| `/chat/advice` | POST | 从 prompt 生成学习建议（非流式） |

#### 5.2.2 小基语音助手（XiaojiCall）—— 人格化 AI 伴侣

位于 `/xiaoji/call`，独立的全屏沉浸式体验。小基拥有角色形象、语音输出、丰富交互反馈。

**5 种动画状态（useXiaojiAvatar composable）**：

| 状态 | 图片 | 触发条件 | 自动恢复 |
|------|------|---------|---------|
| idle | xiaoji_idle.png | 默认待命 | — |
| thinking | xiaoji_thinking.png | 等待 AI 响应 | 收到回复后 → speaking |
| speaking | xiaoji_speaking.png | AI 回复中 | 回复完成后 → happy |
| happy | xiaoji_happy.png | 完成任务 | 2 秒后 → idle |
| sleeping | xiaoji_sleeping.png | 离线/错误 | — |

**交互反馈**（~45 条随机短语库）：

- **单击** → 随机俏皮回应（"嘿嘿，干嘛~ 😄 想跟我聊天吗？"）
- **双击** → 幽默抗议（"救命！我被戳到不行了！"）
- **悬停** → 简短鼓励（"我在听呢 随时都在！"）
- **页面加载** → 随机问候（"你好呀~ 今天想学点什么？"）

每条短语自动 TTS 朗读 + 气泡弹窗（CSS 弹出动画 + 三角尾巴），3 秒自动消失。

**核心功能**：

| 功能 | 实现 | 说明 |
|------|------|------|
| 文字聊天 | `POST /community/xiaoji/chat` | 千问 qwen-flash（`settings.QWEN_CHAT_MODEL`），temperature=0.8，最近 10 条消息为上下文 |
| 图片理解 | `POST /community/xiaoji/vision` | 千问 qwen3.8-flash（`settings.QWEN_VISION_MODEL`；**2026-10-11 由已下线的 qwen3-vl-flash 换过来**） |
| 视频分析 | `POST /community/xiaoji/video-analyze` | 前端每 1 秒抽 1 帧、单次 ≤2 分钟（≤120 帧）；后端每 10 帧一批做有序多图理解（带上一段滚动摘要），最后整体综合；每日 5 分钟（300 帧），北京时间零点重置；原视频留存到 Supabase Storage（≤50MB），`image_url` 存首帧缩略图、`video_url` 存原视频，聊天里可点击播放；`GET /community/xiaoji/video-quota` 查今日剩余 |
| 语音合成 | 浏览器 `SpeechSynthesis` API | 中文 (zh-CN)，可开关 |
| 语音输入 | 浏览器 `SpeechRecognition` API | 中文识别 → 自动发送 |
| 题目评估 | `POST /community/xiaoji/evaluate-question` | 4 维度旧版，保留兼容；网页端「发送题目」已切结构化 |
| 结构化过题 | `POST /community/xiaoji/evaluate-question-steps` | 一次返回 4 步 JSON（读取题目 / 做题中 / 验证答案 / 整理解析）+ 答案 + 知识点；Flutter 分步卡、网页端 `<details>` 折叠卡；`payload` 存历史，刷新可回填 |
| 题集评估 | `POST /community/xiaoji/evaluate-set` | 综合评估含难度匹配/薄弱分析/学习建议 |
| 上下文记忆 | `xiaoji_messages` 表 | 每轮对话存库，回复前拼入最近 10 条上下文 |
| 历史搜索 | `GET /community/xiaoji/messages?search=` | 独立搜索页，ilike 模糊匹配 |

**题目评估 Agent 流水线**（评估时动画展示）：

```
理解 Agent (分析知识点) → 评估 Agent (判断难度等级)
  → 生成 Agent (生成解题思路) → 规划 Agent (制定学习建议)
每步 1.5 秒推进，进度条 + avatar 状态同步
```

**结构化过题（Flutter 2026-12-02；网页端 2026-12-03）**：
`POST /community/xiaoji/evaluate-question-steps` 一次返回
`steps[read/solve/verify/explain] + answer + knowledge_points + reply`。
Flutter 先显示「正在读取题目…」四步等待卡，返回后渲染可点击的分布列表，
默认展开「读取题目」，点任一步在同卡内展开内容；网页端「发送题目」也已
切到该接口，用 `<details>` 渲染四步折叠卡。JSON 解析失败时退化为单步原文，
不阻断聊天。

**历史回填（2026-12-03）**：后端把 `{steps, answer, knowledge_points}`
写进 `xiaoji_messages.payload`（SQL：`backend/sql/xiaoji_message_payload.sql`），
`GET /community/xiaoji/messages` 原样返回；Flutter 重建
`StepEvalCardData`，网页端 `hydrateMessage()` 挂回 `steps`。
旧库未加列时 insert 被拒会自动回退只存文本，聊天不受影响。

**题集逐题过一遍（2026-12-06）**：题集卡里每道题都有「过一遍」入口
（Flutter 卡面前 3 道 + 「查看题目」弹层；网页端题集预览弹层），点击后复用
`POST /community/xiaoji/evaluate-question-steps` 生成该题的四步卡，并照常
写入 `xiaoji_messages.payload`，刷新后可回填。**不做整集自动逐题分析**：
题集一次最多 30 道，自动逐题会一次消耗 30 次模型调用；题集整体评价仍由
`evaluate-set` 出，逐题四步按需触发。

**生产补部署（2026-12-14）**：`reasoning-summary` 与
`evaluate-question-steps` 此前只存在本地，生产后端停在 11-15 的旧版，
App / 网页点「查看思路」「过一遍」会 404。2026-12-14 已上传
`routers/community/xiaoji.py` 与新增的 `services/xiaoji_reasoning.py`
并重启 uvicorn；生产 API **352 → 354 条**，无 token 访问两条路由均 401。

**查看思路：框架化思维卡（JRF，2026-12-14）**：
- 后端 `services/reasoning_frameworks.py` 注册 10 套框架
  （解题 / 概念 / 语言 / 决策 / 日常 / 比较 / 陪伴 / 事实 / 开放 / 通用兜底），
  每套定义段落骨架、适用场景与必须权衡的维度；模型先选 framework，
  再按段落填内容，不能自创段落；
- `POST /community/xiaoji/reasoning-summary` 返回 `{summary, structured}`：
  `structured` 含 `meta{intent,framework,framework_name,why,confidence,
  alternative} / gist / sections[] / tradeoffs[] / boundary[] / answer / next`；
  服务端校验：至少 2 段、至少 1 条取舍；不合法走纯文本 `summary` 兜底；
- App `features/xiaoji/reasoning_card.dart` 在消息气泡下方渲染思路卡：
  框架 chip、为什么选它、编号竖轨段落、知识点 chip、取舍块
  （维度 → 选择 / 理由 / 代价）、边界、结论、下一步；可收起；
  加载骨架屏；旧服务 / 解析失败退回纯文本卡；
- 真实模型验证：数学题走 `problem_solving` 4 段 + 1 条取舍；
  「第一次面试穿什么」走 `everyday` 3 段 + 取舍「稳妥 vs 成长」；
- 验证：后端 `tests/test_xiaoji_reasoning.py` **33/33**、
  `tests/test_reasoning_route.py` **10/10**；Flutter
  `reasoning_card_test.dart` 3 项，全量 **237 项全过**。
- 网页端仍用旧 `summary` 纯文本；结构化字段已返回，后续可复用同一套卡片。

**圆柱体滚动效果**：消息区采用半球渐变——远离底部的消息逐渐透明缩小，产生 3D 纵深感。

**消息卡片类型**：
- 文字消息 / 图片消息（点击放大）/ 题目卡片（标题+题型+难度+选项预览）
- 题集卡片（名称+题数+展开详情）/ 评估结果（📊 小基评价 + 格式化分析）
- 题目卡操作（App，2026-12-14）：原「存到资源库」改为「做题并存到资源库」：
  先 `POST /questions/history/save` 存生成历史，再跳转到正常做题页
  `PracticePage(standalone: true)`，判分走 `/questions/evaluate` 并回写
  掌握度 / 错题本；保存失败仍打开做题并提示；无 id / 题干时提示先查看详情。

> **评估卡字段口径（2026-12-07 修复）**：`/evaluation/deep-analysis` 返回 `{analysis:{summary, personality, diagnosis:{...}}}`。卡面取 `out.analysis`，并把 `diagnosis` 摊平（`rating / core_issue / cause / advice_actions` 都在它下面）；没有可用结论时显示「分析失败」，不再出现只有标题、内容全空的卡。

**聊天记录**（2026-08-17 新增）：
- 进入页面自动定位到最新消息（先渲染再滚动，瞬时跳转避免平滑滚动动画）
- 跨天消息插入日期分隔线（今天 / 昨天 / M月D日 周几 / 跨年带年份），每条消息右侧显示 HH:MM
- 清空记录按钮 → `DELETE /xiaoji/messages/{user_id}`

**搜索页（`/xiaoji/search`，2026-08-17 新增）**：
- 顶部 🔍 按钮进入独立搜索页，输入框自动聚焦
- 防抖 350ms 实时模糊搜索，结果 = 头像 + 我/小基标签 + 时间 + 内容摘要；序号机制丢弃过期结果防竞态
- 输入为空时展示抖音风搜索历史（localStorage 去重最近优先 10 条，可清空；回车/点标签/点结果才写入历史）
- 点击结果 → `/xiaoji/call?highlight={msg_id}` → 聊天页滚动定位居中 + 黄色高亮闪烁 2.4s
- 后端模糊匹配语法为 PostgREST `ilike.*关键词*`（`*` 是通配符；写裸 `%` 会 500）

**记忆链路**：`xiaoji_messages` 表 + `xiaoji_rls_policies.sql` RLS 放行策略（后端统一匿名 key 访问，身份校验在应用层）；未配策略时写入 401、读取空 → 表现为"没有记忆"。

**设置页（XiaojiSettings）**：

| 设置项 | 可选值 |
|--------|--------|
| 名称 | 自定义文本 |
| 性格风格 | 温暖 / 幽默 / 正式 / 鼓励型 |
| 语音速度 | 滑块 1-9（映射 utterance.rate） |
| 音量 | 滑块 1-9 |
| 音色 | 标准女声/男声/童声/温柔女声/甜美女声/知性女声/年轻男声/活力女声（8 种） |
| 主动问候 | 开关 |
| 语音播报 | 开关 |

**后端文件**：`backend/routers/community/xiaoji.py`（~480 行，含消息搜索），独立于主 Chat 系统；顶层 `routers/xiaoji.py` 为兼容层（清空记录等端点仍被前端使用）。

#### 5.2.3 SSE 流式响应处理流水线

AI 对话和题目生成等均采用 **Server-Sent Events (SSE)** 协议实现流式输出。以下是全链路处理细节：

```
流式响应全链路
═══════════════════════════════════════════════════════════════════════

 前端 (ChatArea.vue)                后端 (chat.py)              AI 服务
 ┌───────────────────┐    ┌──────────────────────────┐    ┌──────────┐
 │                   │    │                          │    │          │
 │ 1. 用户输入消息    │    │ POST /chat/send          │    │          │
 │    + 意图识别      │───→│                          │    │          │
 │                   │    │ 2. 敏感词过滤              │    │          │
 │                   │    │    check_content_safety()  │    │          │
 │                   │    │                          │    │          │
 │                   │    │ 3. 获取用户画像            │    │          │
 │                   │    │    get_user_profile()     │    │          │
 │                   │    │                          │    │          │
 │                   │    │ 4. 路由 Agent:            │    │          │
 │                   │    │    intent == "plan"       │    │          │
 │                   │    │    → plan_with_history_   │    │          │
 │                   │    │      stream()             │───→│ DeepSeek │
 │                   │    │                          │    │  (SSE)   │
 │                   │    │ 5. StreamingResponse      │    │          │
 │                   │    │    media_type=            │←───│ 逐 token │
 │                   │    │    "text/event-stream"    │    │ 返回     │
 │                   │    │                          │    │          │
 │ 6. ReadableStream  │←───│  stream_generator():     │    │          │
 │    逐块读取         │    │    for chunk in stream:  │    │          │
 │                   │    │        yield chunk        │    │          │
 │ 7. 打字机渲染      │    │                          │    │          │
 │    text += chunk   │    │                          │    │          │
 │    scrollToBottom()│    │                          │    │          │
 │                   │    │                          │    │          │
 │ 8. 完成标记 ✅     │    │                          │    │          │
 │    后处理:         │    │                          │    │          │
 │    · /chat/title  │    │                          │    │          │
 │    · /chat/summary│    │                          │    │          │
 │    · /chat/log    │    │                          │    │          │
 │    · recordAction │    │                          │    │          │
 └───────────────────┘    └──────────────────────────┘    └──────────┘
```

**前端 ReadableStream 解析**（`ChatArea.vue` 关键逻辑）：

```javascript
// 1. 发起流式请求
const response = await fetch('/api/chat/send', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
  body: JSON.stringify({ messages, user_id, temperature, intent })
})

// 2. 获取 ReadableStream reader
const reader = response.body.getReader()
const decoder = new TextDecoder()
let buffer = ''

// 3. 循环读取
while (true) {
  const { done, value } = await reader.read()
  if (done) break

  buffer += decoder.decode(value, { stream: true })
  // 追加到消息文本，触发 Vue 响应式更新 → 打字机效果
  aiMessage.content += buffer
  buffer = ''
  await nextTick()
  scrollToBottom()
}
```

**流式解析与守卫（2026-10-11 修过一个会打断整条流的 bug）**

三个流式接口（`call_qwen_stream` / `call_llm_stream` / `call_llm_vision_stream`）
原来都写着同一段 —— **没防空**：

```python
for chunk in response:
    if chunk.choices[0].delta.content:   # ← 没防空
        yield chunk.choices[0].delta.content
```

**`qwen3.7-flash` / `qwen3.8-flash` 会在流末尾补一个 `choices=[]` 的 usage 块**
（实测 `qwen3.8-flash` 一次回复 23 块，**第 23 块就是它**；`qwen-flash` 从不发这种块）。
取 `[0]` 当场 `IndexError` → **整条流断在半截**。

> 它**长得不像模型问题**：用户看到的是「说到一半突然没了」，
> 日志里只有一行 `list index out of range`。

三处都加了守卫，测试见 `tests/test_stream_guard.py`（6 项）。
**第 5 项是故意加的灵敏度断言** —— 把修复前的老写法原样抄进来当反例跑一遍，
必须真的抛 `IndexError`。**抓不到旧 bug 的断言等于没写。**

> ⚠️ 影响面：`xiaoji.py:364` 小基流式对话、`xiaoji.py:920` 队员流式、`chat.py:173` DeepSeek 流式。
> 当时没爆，是因为对话档还挂在 `qwen-flash` 上 ——
> **只要把 `QWEN_CHAT_MODEL` 改成 3.7/3.8，小基对话会当场全崩。**

**⚠️ 另注**：`chat_provider` 的「火山/豆包备用通道」（`chat_endpoint_id`、
`doubao_stream_generator` 等）**代码里早已不存在** —— 2026-08-25「LLM 全量收编」时删掉了主链路，
08-22 识图也从豆包切到了 DeepSeek Vision。文档里残留的描述已在本轮清理。

**故障恢复策略**：

| 故障场景 | 检测方式 | 恢复策略 |
|---------|---------|---------|
| AI 响应超时 (55s) | `httpx.ReadTimeout` | 返回错误提示"AI 响应超时，请重试" → 前端显示重试按钮 |
| 流中断（网络波动） | `reader.read()` 异常 | 保留已接收内容 + "[回复中断]" 标记 → 前端显示"继续"按钮 |
| JSON 解析失败 | JSONDecodeError | 降级为纯文本展示（不做结构化解析） |
| 用户画像获取失败 | `get_user_profile()` 异常 | 使用默认画像（`learning_stage="未知"` 等），不影响对话 |

#### 5.2.4 个性化 System Prompt 构建流水线

每次对话请求进入 `/chat/send` 时，系统从 Supabase 拉取用户最新画像并动态构建 system prompt：

```
get_user_profile(user_id) 聚合流程
═══════════════════════════════════════════════════════════════

 ① 查询 profiles 表（学习基础信息）
    GET /rest/v1/profiles?id=eq.{uid}&select=learning_stage,grade,major,
        learning_goal,difficulty_preference,learning_style,daily_study_time
    → profile: { learning_stage: "大学", grade: "大三", major: "计算机科学", ... }

 ② 查询 questions 表（知识点掌握度数据）
    GET /rest/v1/questions?user_id=eq.{uid}&select=topic,mastery_score&limit=50
    → 按 topic 聚合 → 计算 topic 均值 → 排序

 ③ 计算强弱项 TOP5
    weak_topics  = [topic for topic in topics if avg_score < 50][:3]
    strong_topics = [topic for topic in topics if avg_score >= 80][:3]

 ④ 组装返回
    return {
      learning_stage, grade, major, learning_goal,
      difficulty_preference, learning_style, daily_study_time,
      weak_topics, strong_topics
    }

 ⑤ build_system_prompt(profile) 构建完整 prompt
    → 注入角色定义 + 用户背景 + 学习偏好 + 强弱项 + 防幻觉规则
```

**最终 System Prompt 示例**：

```
你是基智，一个热情、博学的AI学习助手。

用户背景：用户是 大学 · 大三 · 计算机科学。

学习偏好：学习目标：通过CET-4考试，偏好难度：中等，讲解偏好：详细讲解。

薄弱知识点：虚拟语气、定语从句。
擅长知识点：一般现在时、名词性从句。

## 行为准则：
1. 根据用户背景和偏好调整回答的深度和风格
2. 如果用户背景未知，保持通用回答
3. 优先关联用户薄弱知识点进行引导

## ⚠️ 防幻觉原则：
1. 不确定的直接说"我不确定"
2. 不编造事实、数据或代码
3. 部分了解时明确说明范围
```

**Agent 模式的 System Prompt 差异**：

| Agent | System Prompt 特点 | Temperature |
|-------|-------------------|-------------|
| Plan Agent | 强调"你是学习规划专家"，注入考纲结构 + 诊断数据 | 0.7 |
| Generate Agent | 强调"你是出题专家"，注入题型限制 + 难度范围 | 0.9 |
| Evaluate Agent | 强调"你是评分专家"，注入评分标准 + 输出 JSON 格式 | 0.3 |
| Chat Agent | 使用 `build_system_prompt()` 动态构建 | 0.7 (默认) |

#### 5.2.5 多模态集成（Vision）

`POST /chat/vision` 支持图片理解，当前实现使用 **DeepSeek V4.1 Flash 原生多模态**（`deepseek-flash`，2026-09-10 由 `deepseek-v4-flash-vision-exp` 实验版切换而来——V4.1 Flash 原生支持图文混合输入，**文本与识图共用同一个模型**，复用 `DEEPSEEK_API_KEY`，图片按 Token 计费单张最多 384 tokens）：

```
图片理解流程：
═════════════════════════════════════════════════

  用户上传图片 + 可选提问
      │
      ▼
  POST /chat/vision { user_id, image_url, question }
      │
      ├─ image_url: 前端将图片转为 base64 Data URL
      │   (支持 JPEG/PNG/GIF/WebP, ≤10MB → 前端压缩)
      │
      ├─ question: 默认 "请描述这张图片的内容"
      │   用户可自定义 (如 "这道题的正确答案是？")
      │
      ▼
  call_llm_vision_stream(image_url, prompt)      # agents/llm_client.py
      │
      ├─ OpenAI 兼容 SDK（base_url 指向 DeepSeek）
      │   model: settings.QWEN_VISION_MODEL
      │          （2026-10-11 换成 qwen3.8-flash —— 原 qwen3-vl-flash 于 10-10 00:00 停服）
      │   messages: [{ role: "user", content: [
      │       { type: "text", text: prompt },
      │       { type: "image_url", image_url: { url: "data:image/..." }}
      │   ]}]
      │   stream: true, timeout: 55.0
      │
      ▼
  StreamingResponse(...)  → 前端流式渲染
```

> ⚠️ **`call_qwen_vision` 没有 `model` 参数** —— `call_qwen` / `call_qwen_stream` 都支持
> 按次覆盖模型，只有识图这个写死读 `settings`。做基准测试时被它绊了一下
> （得改全局设置才测得动）。属接口不一致，**待补**。

**支持场景**：
- 拍题搜答案：用户拍摄纸质试卷 → AI 识别题目 + 给出解答
- 公式 OCR：识别手写/印刷数学公式 → LaTeX 输出
- 图表理解：分析统计图表、流程图 → 文字描述 + 解读
- 多轮图片对话：连续发送多张图片，AI 关联上下文回答

#### 5.2.6 对话后处理与系统集成

每次 AI 回复完成后，前端自动执行后处理流水线：

```
对话后处理流水线（前端异步，不阻塞 UI）
═══════════════════════════════════════════════════════════════

  AI 回复完成 (流结束)
      │
      ├── 1. 首次对话 → POST /chat/title
      │       { user_id, content: 用户首条消息, response: AI 首条回复 }
      │       → call_llm(t=0.5) → "CET-4词汇辨析方法"
      │       → 存储到 sessionStore 作为对话标题
      │       → 失败降级: 取用户消息前20字 + "..."
      │
      ├── 2. generate 意图 → POST /chat/summary
      │       { user_id, content: AI 回复全文 }
      │       → call_llm(t=0.3) → "定语从句专项练习"
      │       → 提取 ≤15 字摘要标签
      │       → 失败降级: 取 AI 回复前15字
      │       ↓
      │    3. POST /chat/log
      │       { user_id, keyword: 摘要标签 }
      │       → 写入 learning_logs 表 (data[] JSONB)
      │       → 时间线中可见 ("定语从句专项练习 - 今天 14:30")
      │
      ├── 4. 所有意图 → recordAction()
      │       POST /career/actions/record { action_type: "chat", metadata: {...} }
      │       → 学程系统计数 (chats 累计、今日消息数)
      │       → 触发成就检查 (messages_500 等)
      │
      └── 5. 敏感内容回扫（异步）
              对 AI 回复做 check_content_safety()
              → 不通过: 标记警告但不删除（人工审核）
```

**各意图后处理差异**：

| 意图 | 标题生成 | 摘要提取 | 日志保存 | 学程记录 |
|------|---------|---------|---------|---------|
| plan | ✅ | — | — | ✅ action_type="use_plan_agent" |
| generate | ✅ | ✅ | ✅ | ✅ action_type="generate_question" |
| evaluate | ✅ | — | — | ✅ action_type="use_evaluate_agent" |
| chat | ✅ | — | — | ✅ action_type="chat" |

---

### 5.3 学程系统


学程是平台的**游戏化激励体系**，通过段位、等级、任务、成就四个维度将学习行为转化为可视化成长路径。采用中国传统文化"求学问道"隐喻——播种、施肥、发芽、拾贝。4 个子页面共用 `CareerSidebar`。

> **Flutter 迁移（2026-12-06）**：App 端把四个子页收成「概览 / 勤耕 / 拾贝 / 登攀」四 Tab；补段位与等级进度、今日施肥 5 条（换一批一次、全清 +50）、播种/施肥/发芽任务、成就进度与领取、好友排行、攀登足迹与段位说明；成就卡使用网页端同款 25 张插画（拾贝 66px / 即将拾贝 34px / 详情 84px）。

```
学程系统整体数据流
═══════════════════════════════════════════════════════════════

  用户操作 (全平台)              action记录               积分计算 & 晋升
  ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
  │ 做题              │    │                  │    │                  │
  │ 对话              │    │ POST /career/    │    │ user_stats 表     │
  │ 打卡              │───→│   actions/record │───→│ points (段位分)   │
  │ 计时器完成         │    │                  │    │ level_points     │
  │ 生成题目           │    │ { action_type,   │    │ (等级分)          │
  │ 创建题集           │    │   user_id,       │    │                  │
  │ 查看报告           │    │   metadata }     │    │ rank (段位)       │
  │ 分享              │    │                  │    │ sub_rank (小段)   │
  │ 消息              │    │ → user_actions   │    │ is_legend        │
  └──────────────────┘    │   表 (原始日志)   │    └────────┬─────────┘
                          └──────────────────┘             │
                                                           │ 计算晋升
  任务系统                    成就系统                      ▼
  ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
  │ 播种 (新手/17个)  │    │ 25 个成就         │    │ rank_history[]   │
  │ 施肥 (每日/36池)  │    │ first_checkin     │    │ 保留最近 50 条   │
  │ 发芽 (长期/21个)  │    │ rank_zhizhi       │    │                  │
  │                  │    │ questions_100     │    │ 前端检测晋升      │
  │ 领取 → claim 表  │    │ ...               │    │ → 升级弹窗       │
  │ → stats/update   │    │                  │    │ → 粒子动画       │
  │ → bonus/claim    │    │ 领取 → achievements│   │                  │
  │                  │    │ 表 → stats/update │    │                  │
  └──────────────────┘    └──────────────────┘    └──────────────────┘

  CareerSidebar (30s 轮询)
  ┌──────────────────────────────────────────────────────┐
  │ GET /career/stats/{user_id}                          │
  │ → 段位图标 + 小段符号 + 积分显示                      │
  │ GET /career/task-progress/{user_id}                  │
  │ → 待领取任务数 红色角标                               │
  │ → 待领取成就数 红色角标                               │
  └──────────────────────────────────────────────────────┘
```

#### 5.3.1 双轨积分体系

两套积分独立运行、并行推进：

**段位积分 (`points`)**：来自任务 `reward` 和成就奖励，驱动段位晋升。

| 段位 | 最低积分 | 小段区间 | 图标 | 颜色 | 权重 |
|------|---------|---------|------|------|------|
| 启程 (Qicheng) | 0 | 0-499 | ◈ | #8B8B8B 灰 | 1 |
| 求索 (Qiusuo) | 500 | 500-999 | ❖ | #4FC3F7 蓝 | 2 |
| 明理 (Mingli) | 1,000 | 1,000-1,499 | ✧ | #4CAF50 绿 | 3 |
| 致知 (Zhizhi) | 1,500 | 1,500-1,999 | ⬖ | #FF9800 橙 | 4 |
| 笃行 (Duxing) | 2,000 | 2,000-2,499 | ⬡ | #CE93D8 紫 | 5 |
| 臻境 (Zhenjing) | 2,500 | 2,500-4,999 | ◆ | #FFD54F 金 | 6 |
| 传说 (Legend) | 5,000 | — (无小段) | ★ | #FF6B6B 红 | 7 |

**小段计算**：每大段 500 分 ÷ 5 小段 = 每小段 100 分。

```
sub = floor((points - rank_base) / 100) + 1  (capped at 5)
符号: ○(V) ◌(IV) ◎(III) ◍(II) ●(I)
```

**晋升触发**：`new_rank ≠ old_rank` 或 `new_sub ≠ old_sub` 时，记录到 `rank_history[]`（保留最近 50 条），前端弹出毛玻璃升级弹窗（自动消失 2.5 秒）。

**等级积分 (`level_points`)**：来自任务 `value` 值，驱动等级提升。等差数列公式：

```
Lv.n 所需总分 = Σ(i+1) for i=1..n  (三角数)
例: Lv.1=2, Lv.2=5, Lv.3=9, Lv.4=14, Lv.5=20, Lv.10=65
```

**等级进度**：
```
currentNeeded = level + 1
currentProgress = levelPoints - Σ(i+1) for i=1..(level-1)
levelProgress = min(100, currentProgress / currentNeeded × 100)%
```

#### 5.3.2 三阶任务体系

所有任务进度由 `user_actions` 表动态计算（每次操作 → `POST /career/actions/record`）。

> ⚠️ **2026-10-01 大更新**：任务总数 播种 17→**24** · 施肥 36→**47** · 发芽 21→**36**（丰收/拾贝 25 个未动）。
> 同时补齐了 **13 个 action 埋点** —— 在此之前视频库、学科计划、社区、词条本**一个 action 都没埋**，
> 而 `add_to_set` / `use_timer` / `conquer_mistake` / `view_report` / `chat` /
> `use_plan_agent` / `use_evaluate_agent` 这 7 个**早在 6~8 月就断了**
> （根因是埋点发的是 `xiaoji_tool`，而任务判定要的是具体 action）。
> **判定逻辑与数据结构完全没变**，只是任务变多、埋点补全。

**播种任务（新手）**：24 个一次性任务，覆盖首次使用各功能。例如：

| 任务 | action | reward | value |
|------|--------|--------|-------|
| 首次登录 | first_login | 5 | 1 |
| 设置昵称 | first_nickname | 10 | 1 |
| 设置头像 | first_avatar | 10 | 1 |
| 首次对话 | first_chat | 15 | 2 |
| 首次出题 | first_generate | 20 | 3 |
| 首次评估 | first_evaluate | 20 | 3 |
| 首次打卡 | first_checkin | 10 | 2 |
| 首次完成题目 | first_complete_question | 15 | 2 |
| 首次创建题集 | first_create_set | 20 | 3 |

进度：二进制（100% 或 0%），记录过即 100%。领取后永久标记"已领取"。

**施肥任务（每日）**：池 47 个。

> ⚠️ **2026-10-01 实测更正**：本节原写「每日随机展示 5 个」—— **代码里没有这回事**。
> `get_task_progress` 是 `for task in DAILY_TASKS:` 直接遍历，接口实测返回**全部 47 条**。
> 「换一批（日限 1 次）」同样没有实现。
> 这是个**产品缺口**：47 条全铺出来，用户根本看不完。
> 要做「池 + 每日抽 5」的话，在后端取 `daily_results` 时抽样即可（`seed` 用当天日期，
> 保证同一天内刷新不变），前端不用改。

例如：

| 任务 | target | reward | value |
|------|--------|--------|-------|
| 发送 5 条消息 | 5 | 10 | 1 |
| 发送 10 条消息 | 10 | 15 | 2 |
| 发送 20 条消息 | 20 | 20 | 3 |
| 做 3 道题 | 3 | 15 | 2 |
| 做 8 道题 | 8 | 25 | 3 |
| 做 15 道题 | 15 | 40 | 5 |
| 学习 15 分钟 | — | 15 | 2 |
| 学习 30 分钟 | — | 25 | 3 |
| 生成 1 道题 | 1 | 15 | 2 |
| 生成 3 道题 | 3 | 25 | 3 |

- 进度 = `min(100%, today_count / target × 100%)`
- 可换一批（日限 1 次），从池中排除当前 5 个后重新随机
- **全部 5 个完成奖励**：+20 段位分 +30 等级分（`POST /career/bonus/claim`）

**发芽任务（长期）**：36 个阶梯式累计任务，设 `requires` 前置链：

> ⚠️ `requires` 存的是**任务名字符串**（不是 id）—— 新加任务时前置必须写全名，
> 写错会导致永久「未解锁」且不报错。2026-10-01 加任务时用脚本验过一遍
> 「所有 `requires` 都能对上现有任务名」。

| 任务 | 前置 | reward | value |
|------|------|--------|-------|
| 累计打卡 3 天 | — | 30 | 3 |
| 累计打卡 7 天 | checkin_3 | 60 | 4 |
| 累计打卡 30 天 | checkin_7 | 150 | 5 |
| 累计打卡 100 天 | checkin_30 | 300 | 7 |
| 累计答 50 题 | — | 40 | 5 |
| 累计答 100 题 | questions_50 | 80 | 6 |
| 累计答 500 题 | questions_100 | 200 | 8 |
| 累计答 1000 题 | questions_500 | 400 | 10 |
| 累计生成 10 题 | — | 30 | 4 |
| 累计生成 50 题 | generate_10 | 80 | 6 |
| 累计生成 200 题 | generate_50 | 200 | 8 |

进度 = `min(100%, total_count / target × 100%)`。未解锁前置任务时显示"🔒 需先完成 XXX"。

> ⚠️ **上面几张示例表的 reward/value 与代码有出入**（例如本表写「累计答 500 题 reward 200」，
> 代码是 300）。**以 `routers/career.py` 的三个常量为准** —— 本节只作结构示意。
> 2026-10-01 已按说明书补齐了「累计答 500/1000 题」两档（代码原先最大只到 200）。

#### 5.3.3 领取动画流水线

领取任务/成就时触发完整动画序列：

```
1. 粒子爆散 (25 颗 ★/✦，随机颜色/大小/角度，~900ms)
2. 金币飞行 (🪙 从领取按钮弧线飞入顶部积分栏，旋转 720°，~600ms)
3. 屏幕闪光 (白色 overlay 淡入淡出)
4. 分数跳动 (积分数字 scale 放大)
5. 毛玻璃 Toast (获得的 rank + level 分弹出)
6. 若触发晋升 → 升级弹窗 ("启程 V → 启程 IV"，2.5 秒自动消失)
7. window.dispatchEvent('task-claimed') → CareerRank 页面实时刷新
```

#### 5.3.4 25 个成就

| ID | 名称 | 条件 | reward | value |
|----|------|------|--------|-------|
| first_checkin | 初入书海 | 首次打卡 | 20 | 5 |
| checkin_7 | 持之以恒 | 打卡 7 次 | 50 | 6 |
| checkin_30 | 勤耕不辍 | 打卡 30 次 | 150 | 7 |
| first_chat | 初试锋芒 | 首次对话 | 15 | 4 |
| first_plan | 思维缜密 | 首次使用规划 Agent | 20 | 5 |
| first_generate | 妙笔生花 | 首次生成题目 | 20 | 5 |
| first_evaluate | 明察秋毫 | 首次使用评估 Agent | 20 | 5 |
| questions_100 | 百题斩 | 答 100 题 | 100 | 6 |
| questions_1000 | 千题斩 | 答 1000 题 | 300 | 9 |
| mistakes_10 | 错题猎手 | 攻克 10 道错题 | 80 | 6 |
| mistakes_100 | 错题克星 | 错题 100 道 | 200 | 9 |
| sets_5 | 题集收藏家 | 创建 5 个题集 | 50 | 6 |
| sets_20 | 题集达人 | 创建 20 个题集 | 150 | 7 |
| sets_50 | 筑梦者 | 创建 50 个题集 | 300 | 8 |
| rank_mingli | 学有所成 | 达明理段位 | 100 | 7 |
| rank_zhizhi | 融会贯通 | 达致知段位 | 150 | 8 |
| rank_duxing | 独当一面 | 达笃行段位 | 200 | 8 |
| rank_zhenjing | 臻于至善 | 达臻境段位 | 300 | 9 |
| legend | 传说 | 达传说段位 | 500 | 10 |
| share_10 | 分享达人 | 分享 10 次 | 80 | 6 |
| study_7 | 学习狂人 | 连续学习 7 天 | 100 | 7 |
| timer_10h | 时间管理 | 计时器累计 10h | 120 | 7 |
| logs_50 | 知识沉淀 | 50 条学习日志 | 100 | 6 |
| report_10 | 学海无涯 | 查看 10 次报告 | 80 | 6 |
| messages_500 | 对话大师 | 发送 500 条消息 | 150 | 7 |

**状态视觉**：🔒 锁定（灰暗低透明度）→ ✨ 待领取（金色脉冲光晕 + "领取"按钮）→ ✅ 已解锁（绿色勾 + 完成日期）。

**前端页面**：`CareerAchievements.vue` 每张成就卡片含自定义 PNG 图标（`/assets/achievements/`）、进度条、点击展开详情弹窗。

#### 5.3.5 数据表与 API

**Supabase 表**：
- `user_stats` — `{user_id, points, level_points, rank, sub_rank, is_legend, achievements[], rank_history[]}`
- `user_actions` — `{user_id, action_type, action_at, metadata}` 原始操作日志
- `user_achievements` — `{user_id, achievement_id, created_at}`
- `user_task_claims` — `{user_id, task_id, task_type}`

**后端 API（/career 前缀，`routers/career.py`）**：

| 端点 | 方法 | 说明 |
|------|------|------|
| `/stats/{user_id}` | GET | 获取段位/等级/成就/晋升历史（首次访问自动创建记录） |
| `/stats/update` | POST | `{points_change, level_points_change}` → 重新计算 rank/sub/level |
| `/task-progress/{user_id}` | GET | 三类任务 + 成就全部进度（动态计算） |
| `/task/claim` | POST | 领取任务 → 写 claims 表 → 调用 stats/update |
| `/bonus/claim` | POST | 领取每日五任务奖励（+20 rank +30 level） |
| `/achievement/claim` | POST | 领取成就 → 检查未重复 → 写入 achievements 表 → stats/update |
| `/actions/record` | POST | 记录操作 `{action_type, metadata}` |
| `/actions/{user_id}` | GET | 获取操作历史 |
| `/actions/stats/{user_id}` | GET | 操作统计（总计各类型/今日各类型/首次标记） |

#### 5.3.6 ⚠️ 加任务之前必读：action 埋点

**任务与成就的进度，全部来自 `user_actions.action_type`。** 一个 action 只要**没有任何
地方 `recordAction` 记它**，挂在它上面的任务就**永远是 0 进度** ——
而界面看起来只是「还没完成」，**不报错、不告警**。

2026-10-01 实测发现的两种情况：

| 情况 | 例子 |
|---|---|
| **新功能从没埋过点** | 视频库 / 学科计划 / 社区 / 词条本 —— 一个 action 都没有 |
| **埋的名字变了**（更隐蔽） | 计时器发的是 `xiaoji_tool`（Agent 触点用），而任务判定要 `use_timer` → 断于 2026-07-11 |

> 💡 **同一个功能有两套诉求时会发两条**：工具面板就是
> `recordAction(uid, 'checkin')` + `recordAction(uid, 'xiaoji_tool', {tool:'checkin'})` ——
> 前者给任务系统，后者给 Agent 触点统计。**加新的工具/入口时要照抄这个双发。**

**加任务前先跑一遍对账**：把常量里用到的 action 与前端实发的 action 比一遍
（脚本在 `_probe_20261001/audit_actions.py`），**零缺失再加**。

**侧边栏集成**：`CareerSidebar` 每 30 秒轮询 `getSidebarBadges()` 获取待领取任务数和待领取成就数，显示为红色角标。

---


### 5.4 社区模块


轻量化学习社交空间。8 个子路由挂在 `/community` 下，共用 `CommunitySidebar`（7 项导航 + 好友请求/消息角标每 30 秒轮询）。

#### 5.4.1 动态广场（CommunityFeed）

**发布**：标题 + 正文（500 字上限）+ 逗号分隔标签 + 单图上传（base64 Data URL）。提交时自动提取 `#话题` + 敏感词过滤。

**信息流**：
- 全部动态 / 好友动态 双筛选
- 关键词搜索（防抖）
- 分页加载（"加载更多"按钮）

**互动操作**：

| 操作 | 实现 | 视觉 |
|------|------|------|
| 点赞 | 乐观更新（本地先切换）→ `POST /community/post/{id}/like` → `like_count++` | ❤ 红色高亮 |
| 取消赞 | `DELETE /community/post/{id}/like` → `like_count--` | ❤ 灰色 |
| 收藏 | `POST /community/post/{id}/collect` → `collect_count++` | 🔖 橙色高亮 |
| 取消收藏 | `DELETE /community/post/{id}/collect` | 🔖 灰色 |
| 评论 | `POST /community/post/{id}/comment`（支持 `parent_id` 嵌套回复） | 展开评论区 |
| 举报 | 选择原因 → `POST /community/report` → 写入 `reports` 表 + 逐个通知全部管理员 | — |
| 删除 | 仅自己帖子 → `DELETE /community/post/{id}` → `ElMessageBox` 确认 | — |

**PostCard 组件**：统一卡片样式——头像(点击→用户主页) / 昵称 / 相对时间("3分钟前"/"2天前") / 更多菜单(举报/删除) / 标题 / 正文(pre-wrap) / #标签(可点击) / 图片缩略图(100×100→点击放大 via `el-image-viewer`) / 互动栏(赞数+评论数+收藏数)。展开评论区后可直接发评论（2026-12-07 起真正调 `POST /community/post/{id}/comment`）：发送中防连点，待审评论显示「待审核」，成功后动态流直接追加评论并更新评论数，不整页刷新。

**后端优化**：帖子列表批量查询 likes/collects/comments（单次 HTTP 获取所有帖子的互动数据，避免 N+1）。

> **Flutter 迁移（2026-12-07）**：App 发布动态支持一张图（jpg/png/webp/gif/bmp ≤10MB），与网页端同口径转 data URL 放进 `images` 数组，正文可为空；动态流卡片显示首图并在多图时提示张数，详情按顺序显示全部图片、点图放大。图片一律 `BoxFit.contain` 不裁切；`images` 同时兼容 jsonb 数组与历史 JSON 字符串。
>
> 私聊 `/community/chat/:friendId` 已迁移：历史 `GET /community/messages/{friendId}`、发送 `POST /community/message`（乐观上屏 + 失败回滚）、实时 `/community/ws?token=&peer=`（25s 心跳 / 10s pong 超时 / 指数退避重连）、打开与收消息标已读；气泡支持图片 / 表情的 `media_url`。App 可发文字、图片（先传 Supabase `chat-images`，再带 `media_url` 发送；配文与图片一起显示），也可发题目 / 题集卡（`question_id` / `question_set_id` + `question_data` 快照，复用「发送题目」弹层的题库 / 生成题目 / 我的题集三个 Tab；历史消息可重建卡片并查看题干、选项、答案与解析）。表情包面板已迁移（静态 / 动图两组，34 个资源随包，消息存 `/stickers/...` 相对路径并映射本地 asset）。私聊页、题目 / 题集卡与表情面板在 390×844 手机宽度下已回归；桌面端原有宽度测试保留。
>
> 用户主页 `/community/user/:userId` 已迁移：`GET /community/profile-card/{id}` 展示资料 / 掌握度 / 成就 / 动态，按 `is_friend` / `request_status` 提供加好友、聊天、删除好友；自己则跳设置。入口在好友列表、找同学结果与动态详情作者。

#### 5.4.2 好友系统（CommunityFriends）

**三栏 Tab**：

| Tab | 功能 |
|-----|------|
| 好友列表 | 小基 AI 置顶（特殊蓝卡 → 点击跳 `/xiaoji/call`）+ 真实好友（头像/昵称/账号/在线绿点 → 聊天/删除） |
| 好友请求 | 待处理请求列表（头像/昵称/时间 → 接受/拒绝），角标实时更新 |
| 搜索用户 | 按账号搜索 → 结果标注状态（已是好友 / 已发送请求 / 添加好友） |

**好友关系**：双向查询（`WHERE user_id=x OR friend_id=x`），状态 `pending → accepted → rejected`。

**30 秒轮询**保持在线状态和请求列表最新。

#### 5.4.3 私聊（CommunityChat）

**消息类型**：

| 类型 | 实现 | 视觉 |
|------|------|------|
| 文本 | 右对齐蓝底（我方）/ 左对齐灰底（对方） | 气泡 |
| 图片 | base64 传输 → 缩略图 → 点击 `el-image-viewer` 放大 | 带阴影圆角 |
| 题目卡片 | 含 `question_data` 完整题目 JSON → 标题+题型徽章+难度+内容预览 | 可点击 → 跳转 `/do-question/{id}` |

**题目分享**：从生成历史或题集选择题目 → 以完整 JSON 嵌入消息 → 接收方直接做题。

**语音输入**：浏览器 `SpeechRecognition` API（zh-CN）→ 识别结果自动填入并发送。

**小基模式**：与小基对话时切换 API → `POST /community/xiaoji/chat`（千问 qwen-flash）→ TTS 朗读回复。

#### 5.4.4 好友排行（Rank）

- 数据源：`GET /community/friends/rank`（好友 + 本人）
- 排序：段位权重（传说 7→启程 1）→ 小段（V→I）→ 积分
- 前三名 🥇🥈🥉 金银铜底色 + 本人蓝色边框 "(我)"

#### 5.4.5 学习成果卡（CommunityProfileCard）

**暗色主题卡片**内容：
- 几何 SVG 装饰（多边形/圆形/线条/点）+ 5 色渐变背景
- 4 个彩色光晕（蓝/紫/粉/绿 glow blob）
- 72px 头像 + 渐变边框 + 昵称 + 账号 + 简介（引用线）
- 等级/段位/积分 徽章
- 统计行：总积分 / 学习天数 / 成就数 / 打卡天数
- 知识点掌握度色卡（红→绿 20 级渐变，每张标签：薄弱/待巩固/优势）
- 成就徽章（图标+名称，主题色背景）
- 最近 5 条活动（图标+文字+相对时间）

**自定义**：可选展示知识点（最多 10）+ 成就（最多 8），保存到 `profile_card_settings` 表。

**导出**：html2canvas (4x scale) + jsPDF → PNG/PDF（`基智学习成果卡_{昵称}.png`）。

#### 5.4.6 后端架构

`backend/routers/community/` 下设 5 个子路由（`__init__.py` 组合挂载在 `/community` 前缀）：

```
community/ 包结构
═══════════════════════════════════════════════════════

  __init__.py (路由组装)
  ┌───────────────────────────────────────────────────┐
  │ router = APIRouter(prefix="/community")           │
  │ router.include_router(posts.router)               │
  │ router.include_router(friends.router)            │
  │ router.include_router(messages.router)           │
  │ router.include_router(notifications.router)      │
  │ router.include_router(xiaoji.router)  ← 独立挂载  │
  └───────────────────────────────────────────────────┘
           │          │          │          │
           ▼          ▼          ▼          ▼
  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐
  │ posts.py │ │friends.py│ │messages  │ │xiaoji.py     │
  │          │ │          │ │.py       │ │              │
  │ 动态广场  │ │ 好友系统  │ │ 私聊     │ │ 小基助手     │
  │ 点赞收藏  │ │ 请求排行  │ │ 题集分享  │ │ 评估流水线   │
  │ 评论举报  │ │ 在线状态  │ │ 语音消息  │ │ TTS/ASR     │
  └──────────┘ └──────────┘ └──────────┘ └──────────────┘
                          │
                          ▼
                  ┌──────────────┐
                  │notification  │
                  │s.py          │
                  │ 消息中心      │
                  │ 每日生成      │
                  └──────────────┘
```

| 文件 | 职责 | 端点数 |
|------|------|--------|
| `posts.py` | 动态 CRUD + 点赞/收藏/评论 + 批量查询优化 | ~10 |
| `friends.py` | 好友关系/请求/搜索/排行 | ~7 |
| `messages.py` | 私聊/题集分享(接受/拒绝)/举报(含邮件通知)/收藏/资料卡 | ~12 |
| `xiaoji.py` | 小基聊天/视觉/TTS/ASR/题目评估/题集评估/流式评估 | ~13 |
| `notifications.py` | 消息中心/角标/通知设置/每日生成（见 5.8） | ~10 |
| `models.py` | Pydantic schema 定义 | — |

**批量查询优化模式**（以帖子列表为例）：

```python
# ❌ N+1 问题：逐帖查询互动数据
for post in posts:
    likes = await get_likes(post.id)    # 每个帖子 1 次 HTTP 请求
    collects = await get_collects(post.id)
    comments = await get_comments(post.id)

# ✅ 批量查询：1 次 HTTP 请求获取所有帖子的互动数据
post_ids = [p["id"] for p in posts]
likes = await client.get(
    f"/post_likes?post_id=in.({','.join(post_ids)})"
)
# Supabase in() 语法：多个值用逗号分隔，单次查询返回所有结果
# 然后在 Python 中按 post_id 分组分发到各帖子
```

**好友排行算法**：
```python
# GET /community/friends/rank
# 1. 获取好友列表 + 本人
friend_ids = [...] + [current_user]

# 2. 批量查好友的 user_stats
stats = await client.get(
    f"/user_stats?user_id=in.({','.join(friend_ids)})"
)

# 3. 排序：段位权重 DESC → 小段 DESC → 积分 DESC
RANK_WEIGHTS = {
    "legend": 7, "zhenjing": 6, "duxing": 5,
    "zhizhi": 4, "mingli": 3, "qiusuo": 2, "qicheng": 1
}

def sort_key(stat):
    rank_w = RANK_WEIGHTS.get(stat.get("rank", ""), 0)
    sub_w = 5 - (stat.get("sub_rank") or 1)  # V=4, IV=3, III=2, II=1, I=0
    return (rank_w, sub_w, stat.get("points", 0))

sorted_stats = sorted(stats, key=sort_key, reverse=True)
```

**举报邮件通知**（2026-10-17 改版）：
```python
# 用户举报 → 后端处理:
# 1. 写入 content_reports 表
# 2. get_admin_emails() 从 profiles 解析全部 admin/super_admin
#    （过滤停用、按邮箱去重；查询失败回落 EMAIL_RECEIVER）
# 3. 逐个发送 HTML 通知（红色主题、24 小时处理提醒、/admin/reports 直达按钮）
# 4. 单个收件人失败只记日志，不影响举报提交，也不影响其余管理员
from utils.email import send_report_email
send_report_email(
    reporter_nickname, target_type, target_id, reason,
    target_content, target_author,
)
```

所有用户内容经 `sensitive_words.check_content_safety()` 过滤。

---


### 5.5 资源库


位于 `/resource-lib`，是学习内容的创作和管理中心。顶部掌握度看板 + 5 个功能 Tab。

#### 5.5.1 掌握度看板

数据源：`GET /questions/mastery/{user_id}` → 按 `normalized_topic` 聚合，返回 `[{topic, mastery_score, question_count}]`。

**统计指标**：
- 总知识点数 `totalTopics`
- 已掌握 (≥80%) `masteredTopics`
- 薄弱 (<60%) `weakTopics`
- 平均掌握度 `avgMastery`

**展示**：
- 红→绿 20 级渐变色条（`#FF0000` → `#006600`，每 5 分一阶）
- 三个比例条：薄弱(红) / 待巩固(黄) / 优势(绿) 百分比
- 最薄弱 4 个知识点卡片（渐变红底 → "攻克"按钮 → 跳转 `/generate-from-mastery?topic=X`）

#### 5.5.2 五大功能 Tab

**生成题目（GenerateForm）**：

选分类/知识点/题型（choice/fill/cloze/translation/essay/short_answer/programming）/难度（简单=2.0/中等=6.0/困难=8.5）/额外备注 → `POST /questions/generate` → DeepSeek 出题（temperature=0.9）→ 写入 `questions` 表 + `generation_history` 表 → `recordAction('generate_question')` → 跳转 `/do-question`。

**我的题集（QuestionSets）**：

- 创建：名称 + 描述 + 类型 → 写入 `question_sets` 表
- 管理：添加/移除题目，按掌握度排序
- 掌握度：客户端遍历题目 mastery_score 取加权平均
- 进度条：红→绿渐变色
- 分享：`POST /community/share/set` 发送给好友 → 好友接收后 " (来自分享)" 后缀保存

**错题本（MistakeBook）**：

```
收录: mastery_score < 60 → is_mistake=true, mistake_status="learning"
攻克: 再次作答 mastery_score ≥ 60 → mistake_status="conquered"
```

双 Tab："学习中" / "已攻克"。每道错题显示题目 + 你的答案 + 正确答案 + "复习"按钮 → 跳转做题。

**生成历史（GenerationHistory）**：所有 AI 生成题目列表，按题型筛选 + 关键词搜索 + 分页。状态：待练习 / 已练习 / 已掌握。

**评估中心**：内嵌 4 张快捷卡片（学情报告/维度宇宙/评估表/学习建议）→ 点击跳转对应页面。

#### 5.5.3 错题本机制（学科计划侧）

在学科计划详情页的"错题本"Tab 中：

```
单计划错题: GET /plans/{plan_id}/mistakes
  → 查 question_records WHERE is_correct=false AND plan_id=...
  → 提取 question_id → bank_get_by_ids() 从本地题库取题目详情
  → 返回 { mistakes: [{record, question}] }

跨考纲错题总览: GET /mistakes/overview
  → 查所有 is_correct=false 记录 → 按 question_id 计数

跨考纲随机练习: GET /mistakes/practice?limit=10
  → 批量查 plan→syllabus 映射 (Supabase in() 单次查询)
  → 跨考纲查题 → shuffle → 返回
```

#### 5.5.4 知识点掌握度算法（EWMA）

```
IF 首次答题该知识点:
    mastery_score = 70.0 (答对) 或 30.0 (答错)
    total_count = 1, correct_count = 1 或 0

ELSE:
    total_count += 1
    correct_count += (1 if 答对 else 0)
    mastery_score = mastery_score × 0.7 + (100 if 答对 else 0) × 0.3
```

历史权重 70%，最近一次 30%。防止一次失误/超常发挥剧烈波动。存储于 `user_kp_mastery` 表（`UNIQUE(user_id, plan_id, kp_name)` 保证每个知识点仅一行）。

#### 5.5.5 题目生成 Agent 流水线

```
POST /questions/generate 全链路
═══════════════════════════════════════════════════════════════

 前端 GenerateForm
 ┌──────────────────────────┐
 │ 分类: [vocabulary ▼]     │
 │ 知识点: [高频核心词]      │
 │ 题型: [choice ▼]         │
 │ 难度: [●●●○○] 6.0       │
 │ 额外备注: "侧重近义词辨析" │
 │ [🚀 生成题目]            │
 └──────────┬───────────────┘
            │ POST /questions/generate
            ▼
 后端 questions.py
 ┌──────────────────────────────────────────────────────────┐
 │                                                          │
 │ 1. 按「题型轴 × 学科轴」拼 prompt                          │
 │    ┌── 题型轴 QTYPE_SPECS（7 种题型各自一份）               │
 │    │     任务说明 + 答案写法 + 输出字段表 + 禁止项           │
 │    │     只有选择题带 options；判断题答案是「正确/错误」、    │
 │    │     计算题是数值或表达式、编程题是完整可跑程序           │
 │    ├── 学科轴 SUBJECT_DISCIPLINE（11 个学科各自的用词/      │
 │    │     例子/禁止项）                                     │
 │    └── 角度池 ANGLES_COMMON / ANGLES_CS（按学科选池）       │
 │                                                          │
 │    ⚠ 2026-09-11 之前是**所有题型共用一套固定模板**（下面这段   │
 │    就是被删掉的旧写法）。后果实测过：判断题和计算题的答案    │
 │    双双变成选项字母 "A"——因为 hardcode 的 options 被硬塞给了 │
 │    根本不该有选项的题型。                                   │
 │      旧:  "options": {{"A": "...", "B": "...", ...}},     │
 │           "answer": "A",        ← 判断题也这么返回         │
 │    现在: 输出字段完全由题型决定，编程题沿用题库已有的标准      │
 │          schema（题库 19,338 题就是它生成的）               │
 │                                                          │
 │ 2. call_llm(prompt, temperature=0.9, schema=该题型 schema) │
 │                                                          │
 │ 3. 按 schema 校验并提取 JSON（不合法则带错误重试）           │
 │                                                          │
 │ 4. 敏感词过滤                                             │
 │    check_content_safety(title + content + answer)         │
 │    → 不通过: HTTP 400 + "生成内容包含敏感信息"              │
 │                                                          │
 │ 4.5 编程题质检闸 ★（只对编程题）                            │
 │    「改提示词」解决不了「模型自己算错数」——实测 17 条用例里   │
 │    只有 13 条跟它自己的参考答案对得上（76%）。               │
 │    所以生成后**真跑一遍参考答案**：                          │
 │      ├─ 全部用例通过      → 放行                           │
 │      ├─ 与参考解不一致    → 带上实跑证据让模型修（≤2 轮）     │
 │      │                     ⚠ 修复调用必须带 schema，否则模型  │
 │      │                       只能自己编格式，每轮都白修       │
 │      └─ 2 轮后仍不过      → HTTP 502 如实报错，**不落库**     │
 │    效果：落库题用例通过率 76% → 100%（15/15）；生成耗时 6s→9s │
 │                                                          │
 │ 5. 写入 Supabase                                         │
 │    POST /rest/v1/questions {                             │
 │      user_id, title, question_type, difficulty_score,    │
 │      category, topic, options, answer, explanation,      │
 │      hint, source: "generated", parent_id: null,         │
 │      starter_code, test_cases    ← 09-11 起补齐（原先整体丢弃）│
 │    }                                                     │
 │                                                          │
 │ 6. 写入生成历史                                           │
 │    POST /rest/v1/generation_history {                    │
 │      user_id, question_id, topic, question_type,         │
 │      difficulty_score, created_at                        │
 │    }                                                     │
 │                                                          │
 │ 7. 记录学程动作                                           │
 │    POST /career/actions/record {                         │
 │      action_type: "generate_question"                    │
 │    }                                                     │
 │                                                          │
 │ 8. 返回 → 前端跳转 /do-question/{new_id}                  │
 └──────────────────────────────────────────────────────────┘
```

**AI 出题的 JSON 容错提取**（`extract_json_from_response()`）：

```python
def extract_json_from_response(response: str) -> dict:
    text = response.strip()
    # 策略 1: 找第一个 { 和最后一个 }
    start = text.find('{')
    end = text.rfind('}')
    if start == -1 or end == -1:
        raise ValueError("未找到 JSON 对象")
    json_str = text[start:end + 1]
    # 策略 2: 尝试直接解析
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        # 单题生成按题型 schema 校验，不合法就带错误信息让模型重试，
        # 不做题库批量生成那种多层剥离容错
        raise ValueError("JSON 解析失败")
```

**与批量题库生成的区别**：

| 维度 | 单题生成 (`/questions/generate`) | 批量生成 (`seed_all_banks.py`) |
|------|----------------------------------|-------------------------------|
| 触发方式 | 用户手动，UI 交互 | 脚本执行，命令行触发 |
| 生成量 | 1 题/次 | 按批次 (BATCH_SIZE=6)，可达数千题 |
| Temperature | 0.9（高多样性） | 0.7（平衡质量和多样性） |
| JSON 容错 | 按题型 schema 校验，不合法带错误重试 | 多层容错链（括号计数+回退+剥离+类型过滤） |
| 存储位置 | Supabase `questions` 表 | 本地 JSON 文件 (`data/*.json`) |
| 去重 | 无（用户手动生成不检查重复） | UUID + ID 去重 |

#### 5.5.6 资源库数据模型与持久化策略

**涉及的 Supabase 表**：

| 表名 | 用途 | 关键列 | 索引 |
|------|------|--------|------|
| `questions` | AI 生成题目 + 用户创建的题目 | `user_id, topic, question_type, difficulty_score, mastery_score` | `user_id`, `topic` |
| `question_sets` | 用户创建的题集 | `user_id, name, description, set_type, question_ids[]` | `user_id` |
| `generation_history` | 题目生成记录（用于历史Tab） | `user_id, question_id, topic, question_type, difficulty_score` | `user_id`, `created_at DESC` |
| `learning_logs` | 学习日志 | `user_id, data (JSONB)` | `user_id` |

**掌握度看板数据聚合流程**：

```
GET /questions/mastery/{user_id}
═══════════════════════════════════════════════════════

  ① 查询 questions 表
     GET /rest/v1/questions?user_id=eq.{uid}
        &select=topic,mastery_score,normalized_topic
        &order=created_at.desc&limit=200

  ② 按 normalized_topic 分组聚合
     topics = {}
     for q in questions:
         nt = q.get("normalized_topic") or q.get("topic") or "未分类"
         if nt not in topics:
             topics[nt] = { "scores": [], "count": 0 }
         topics[nt]["scores"].append(q.get("mastery_score", 0))
         topics[nt]["count"] += 1

  ③ 计算每个 topic 的统计值
     result = []
     for topic_name, data in topics.items():
         avg_score = sum(data["scores"]) / len(data["scores"])
         result.append({
             "topic": topic_name,
             "mastery_score": round(avg_score, 1),
             "question_count": data["count"]
         })

  ④ 排序 → 返回
     return sorted(result, key=lambda x: x["mastery_score"])
```

**前端色阶映射（红→绿 20 级）**：

```javascript
// mastery_score: 0-100
// 色阶: #FF0000 (0分, 红) → #FF9900 (25分) → #CCFF00 (50分) → #33CC00 (75分) → #006600 (100分, 绿)
function getMasteryColor(score) {
  const ratio = score / 100
  // 红色分量: 255→0
  const r = Math.round(255 * (1 - ratio))
  // 绿色分量: 0→102
  const g = Math.round(102 * ratio)
  return `rgb(${r}, ${Math.max(0, Math.round(255 * (0.5 - Math.abs(ratio - 0.5) * 2)))}, ${g})`
}
```

**题集管理的数据流**：

```
创建题集:
  POST /questions/sets { name, description, set_type }
  → INSERT INTO question_sets → 返回 set_id

添加题目:
  PUT /questions/sets/{set_id} { question_ids: [...new_ids] }
  → 读取当前 question_ids → 合并去重 → PATCH 更新

删除题目:
  PUT /questions/sets/{set_id} { question_ids: 过滤后的ids }
  → 过滤掉要删除的 id → PATCH 更新

掌握度计算:
  客户端遍历 question_ids → 逐题查 mastery_score → 取加权平均

分享题集:
  POST /community/share/set { friend_id, set_data }
  → 好友接收后保存为 "题集名 (来自分享)" → 写入好友的 question_sets
```

**GenerationHistory 的状态机**：

```
题目状态流转:
  generated ──→ practiced ──→ mastered
  (AI生成)     (用户做过)     (掌握度≥80%)

状态判定逻辑（客户端）:
  for each generation:
      question = findQuestion(generation.question_id)
      if !question: status = "generated"            // 题目可能已被删除
      else if question.mastery_score >= 80: status = "mastered"
      else if question.last_practiced_at: status = "practiced"
      else: status = "generated"
```

---


### 5.6 评估中心


位于 `/evaluation-center`，学习诊断和规划的总入口。三张渐变毛玻璃卡片作为导航枢纽。

#### 5.6.1 学情报告（EvaluationReport）

路由 `/evaluation-report`，数据源 `GET /questions/mastery/{user_id}`。

**4 项统计卡片**：总知识点 / 已掌握(≥80%) / 薄弱(<60%) / 平均掌握度(%)

**三层分布比例条**：薄弱(红) / 待巩固(黄) / 优势(绿)，各带百分比

**知识点详情列表**：筛选（全部/薄弱/待巩固/优势）+ 搜索 → 每条含名称 + 20 级色条 + 百分比 + 状态徽章

**近期活动时间线**：checkin / answer_question / generate_question / achievement_unlocked / set_created / timer_completed / mistake_conquered / level_up / rank_up / chat / view_report — 各有对应 emoji 图标

**PDF 导出**：html2canvas (2x scale, #1a1a2e 底色) + jsPDF → 多页 A4 切片（10mm 边距）

#### 5.6.2 评估表（EvaluationTable）

路由 `/evaluation-table`，数据源 `GET /evaluation/profile-data?user_id=...`。

**综合评分环**：SVG 圆环进度（0-100 分）→ 动画光晕 + 五级评价：

| 评分 | 等级 | 颜色 |
|------|------|------|
| ≥85 | 巅峰期 | #FFD700 金 |
| ≥70 | 卓越期 | #8B5CF6 紫 |
| ≥50 | 精进期 | #409EFF 蓝 |
| ≥30 | 筑基期 | #F59E0B 琥珀 |
| <30 | 开拓期 | #EF4444 红 |

**六维雷达图（K-C-E-G-I-P）**：

| 维度 | 评分逻辑 | 颜色 |
|------|---------|------|
| **K 知识基础** | `questions` 表所有 topic 的 mastery_score 取均值 (0-100) | #409EFF 蓝 |
| **C 认知风格** | `generation_history` 题型分布：选择题>55%→视觉型, >30%→综合型, 否则文字型（固定 55 分） | #8B5CF6 紫 |
| **E 易错偏好** | `conquered_mistakes / total_mistakes × 100`（已攻克比例） | #F59E0B 琥珀 |
| **G 学习目标** | `min(100, question_sets_count × 20)`（每个题集 20 分） | #22C55E 绿 |
| **I 兴趣领域** | `min(100, interest_fields_count × 20)`（每个兴趣方向 20 分） | #EC4899 粉 |
| **P 学习人格** | 综合标签评估（固定 55 分，含类型+标签+描述） | #06B6D4 青 |

**综合评分** = 六维算术平均。各维度卡片含图标 + 名称 + 分数 + 渐变色进度条（脉冲点）。

**学习人格卡片**：渐变微光字体 + 浮动 emoji + 类型名称（探索型/稳健型/创新型/专注型/均衡型）+ 特征标签 + 描述文案。

**智能诊断 4 卡**：
1. **核心优势**：分数 ≥70 的 TOP2 维度
2. **待提升维度**：分数 <60 的 TOP2 维度
3. **成长潜力**：60-70 区间的首个维度
4. **学习建议**：优先攻克最弱维度

**生成规划**：将诊断数据编码为 URL 参数 → `/plan-preview?name=强化X·攻克Y&weaknesses=...&strengths=...&stage=...&difficulty=...`

**PDF 导出**：与学情报告相同技术栈。

#### 5.6.3 学习规划（LearningPlan）

路由 `/learning-plan`，AI 驱动的长期学习路径生成。

> **Flutter 迁移（2026-12-06）**：App 端计划详情按日期分组（锁定日期会提示），学习内容点进完整正文页、题目「去做 / 再做一次」进做题页、学习视频检索 / 生成 / 播放（禁拖进度、播完标完成）；新建计划改为「表单 → 规划预览 → 确认生成」，任务按网页端生成学习内容 + 全部题目 + 每个知识点视频。学情报告 / 评估表同时支持导出 A4 文本 PDF。

**生成流程**：
```
POST /learning-plan/generate-tasks {keywords, difficulty, daily_minutes, total_days}
  → AI 按天拆分知识点 → 每天含 {topic, content, video_query, questions[]}
  → 失败时降级为 total_days 阶段模板计划

POST /learning-plan/create {user_id, name, stage, ..., tasks[]}
  → 写入 learning_plans + learning_tasks 表
```

**任务管理**：
- 按日期解锁（每日新任务自动开放）
- `PUT /learning-plan/task/status` 完成标记 → 自动计算计划总进度
- 进度 ≥100% → 计划自动标记 `completed`
- `DELETE /learning-plan/delete/{plan_id}` 级联删除

---


### 5.7 个人画像（维度宇宙）


位于 `/profile-card`，平台最具视觉冲击力的页面——一个**黑洞星系**：正中是黑洞，九颗程序化行星各有轨道，数据源与评估表共用 `GET /evaluation/profile-data`。

> **Flutter 迁移（2026-12-06）**：App 端用 Flutter 原生画布重建二维伪 3D 宇宙（九星 / 黑洞 / 拖拽旋转 / 滚轮缩放 / 悬停坐标），九维详情改为深色毛玻璃卡片（知识环形网格、能力雷达 + 列表、13 周热力、环形占比、错题树图、成长折线、人格星核、兴趣气泡、双栏洞见），详情高度按内容自适应。AI 洞见新增后端 `POST /evaluation/profile-insight-stream` 实时流式生成，失败回落静态 `ai_summary` 并可重试；星点 / 星尘改为世界坐标，随相机旋转与缩放变化。

> 2026-09-12 星图化重做、2026-09-15 程序化星球 + 中央天体改黑洞。下面描述的是这两轮之后的现状。

#### 5.7.1 3D 场景架构

**深空背景**：远层 18000 颗微星（范围 ±1600，让机位能落在星空内部——从外面看会看到立方体轮廓，从里面看只有满天星、没有边界）+ 填充星 + 近景亮星 + 尘埃带 + 星云光斑。
`sizeAttenuation` 全部关闭，否则远处的星会缩到亚像素等于消失。

**中央黑洞**（`utils/blackHole.js`）：三个部件
- **事件视界**：纯黑球。`MeshBasicMaterial` 不受光照，贴上去就是全黑，把背后星空彻底吃掉
- **光子环 + 透镜弧**：一张朝向镜头的程序化贴图（billboard）。真做引力透镜要单独一整套后处理，而招牌观感——视界边缘一圈细亮环、外加吸积盘远侧的光被弯折到视界上下各成一道弧——一张贴图就能拿到，且镜头转到任何角度都成立
- **吸积盘**：赤道面上的环，缓慢自转（0.0022/帧）。内缘白热、向外幂律冷却，叠角向条纹做湍流

配色跟随用户「外观色」：视界按物理就该是黑的，主题色落在吸积盘与光子环上。中心那盏点光源保留（黑洞不发光，但吸积盘极亮，行星仍该被中心照亮）。

**9 颗行星**（`utils/planetTexture.js`）：**全部地表都是运行时程序化生成的**，不依赖任何图片资源。
- 六个生成器 × 九套配方，按维度主题分配：`terran`（大陆+海洋+极冠）/ `gas`（纬向条纹+大红斑）/ `ice`（冰板块+裂纹）/ `rock`（fBm 地形+16 个陨坑）/ `lava`（冷壳+发光熔岩缝）/ `ocean`（全球皆水+域扭曲洋流）
- 关键做法：**不按 (u,v) 平面采噪声**，而是先把每个纹素换算成它在球面上的真实单位方向，再拿这个方向采 3D 噪声——噪声本身就定义在球面上，等距圆柱投影的**左右接缝与两极挤压**自然都不存在
- 每颗另有独立云层球（转得比地表快，0.016 vs 0.010 → 有视差）+ 径向分带光环，部分指标星带环

**星图坐标系**：同心刻度环 + 12 条辐射线构成极坐标网格，让"几个球在飘"变成"一张星图"。

**侧栏维度清单**：九维各带真实数值与数据状态（标「N / 9 有数据」），点它和点星球是同一条路径。

**右上角坐标面板**：常驻显示当前（悬停或默认第一颗）行星的轨道半径 R / 相位角 θ / 轨道倾角 i / 离面高度 y，实时跳动。

**交互**：OrbitControls（拖动旋转/滚轮缩放）→ Raycaster 悬停检测 → 点击 → 摄像机飞入动画 → 展开详情面板。
**退出宇宙靠点中央黑洞**（2026-09-12 移除了顶栏返回键；底栏有「点中央黑洞退出」提示——黑洞比原来的亮恒星暗得多，不加提示不好找）。
**维度深链** `/profile-card?dim=knowledge` 可直达某个维度，可分享、刷新保持。

**转场**：
- **进场**：从虚空推进（起点距离 1100，落在星空内部），**对数插值**——线性插值时视张角按 1/d 变化，前 80% 时间几乎没动静、最后 15% 猛扑进来，观感就成了硬切而不是靠近
- **出场**：九颗行星依次螺旋坠入黑洞（内圈先落，角速度随半径暴涨）→ 星尘从远处旋转着涌来 → 直接切主页。全程在 3D 里完成，**不盖 DOM 遮罩**
  - 两个关键项：角速度必须随半径暴涨（少了它行星只是沿半径笔直滑向中心，像掉下去而不是被卷进去）；缩放跟着**半径**而不是时间走（行星半径与视界相当，不在贴近时收掉的话是行星盖住黑洞，而不是黑洞吃掉行星）

#### 5.7.2 九维详情

| 行星 | 名称 | 图表类型 | 数据来源 | 颜色 | 轨道半径 | 速度 |
|------|------|---------|---------|------|---------|------|
| 1 | 知识星系 | **极坐标星爆图** | `knowledge_base.list` → 每个知识点一根射线，**长度与颜色表掌握度**，取最高 18 个 | #409eff | 2.8 | 0.15 |
| 2 | 能力雷达 | ECharts 雷达图（**轴数 < 3 时自动降级为横向渐变条**） | `ability_radar` — 5 项能力指标（概念理解/计算能力/逻辑推理/记忆能力/应用实践） | #8b5cf6 | 3.6 | 0.12 |
| 3 | 学习节奏 | ECharts 日历热力图 | `learning_rhythm.calendar[]` — 90 天活跃度 + 连续天数/最长连续/总活跃天数 | #10b981 | 4.4 | 0.10 |
| 4 | 认知偏好 | ECharts 横向柱状图 | `cognitive_preference.types` — 各题型分布 | #f59e0b | 5.2 | 0.09 |
| 5 | 易错地图 | ECharts 矩形树图 | `mistake_map.list[]` — **色相表攻克率、明度表错题量**（只按攻克率上色的话，攻克率低的账号会糊成一堵一模一样的红墙） | #ef4444 | 6.0 | 0.08 |
| 6 | 成长轨迹 | ECharts 折线图（发光折线 + 渐变面积 + 均值参考线） | `growth_trajectory.points[]` — 掌握度从首次到最近 | #06b6d4 | 6.8 | 0.07 |
| 7 | 学习人格 | CSS 动画卡片 | `personality` — 类型(梯度微光字体) + 标签 + 描述文案 + 浮动 emoji | #ec4899 | 7.6 | 0.06 |
| 8 | 兴趣星云 | Three.js CSS3DRenderer 球面 | `interest_field.list[]` — 黄金角分布标签球 | #f97316 | 8.4 | 0.05 |
| 9 | AI 洞见 | 洞察卡 | `ai_summary` + `ai_actions` — **一条非显而易见的洞察 + 2~3 条可执行行动**（每条锚定真实知识点或数字）。LLM 挂了用规则从真实数据兜底 | #a78bfa | 9.2 | 0.04 |

**统一视觉语言**：每个维度一张 `dim-card` 容器（渐变面 + 描边 + 内高光 + 投影，图表不再裸浮在面板上）+ 一行**真实数据的 KPI 摘要**（绿=好、琥珀=弱）；所有图表共用 `TIP` / `AXIS_LABEL` / `SPLIT_LINE` 三个常量，并统一带 tooltip——没有 tooltip 时知识/能力/认知/成长四个图根本读不出数值。

#### 5.7.3 后端数据聚合（evaluation.py）

`GET /evaluation/profile-data` 聚合以下 Supabase 表：

| 数据域 | 来源表 | 聚合方式 |
|--------|--------|---------|
| knowledge_base | `questions` | 按 `normalized_topic` 分组取 avg(mastery_score)，**只统计已作答的题** |
| ability_radar | `questions` | **关键词优先 + 题型兜底**（`TYPE_TO_ABILITY`）映射到 5 个能力类目 |
| learning_rhythm | **`user_actions`** | 近 90 天日历 + current/max streak + 活跃时段分布 |
| cognitive_preference | `generation_history` | 题型分布统计 → 标签（视觉型/文字型/综合型） |
| mistake_map | `questions` | `is_mistake` 按 topic 计数 + 攻克率 |
| growth_trajectory | `questions` | 按日期聚合 mastery_score，取最近 30 个点 |
| personality | 综合推导 | 学习阶段 + 风格 + 强弱项 → 类型标签 + 描述 |
| interest_field | `generation_history` | topic 频率排名 TOP12 |
| ai_summary / ai_actions | LLM 生成 | 一条洞察 + 2~3 条可执行行动；失败时用规则从真实数据兜底 |

**两个容易踩的坑（2026-09-11 修）**：

1. **`mastery_score = 0` 不是真分数**。生成题默认值就是 0，用户 200 道生成题里 161 道从没作答过；把它们一起算平均会把知识星系的平均掌握度拉到 ~0。过滤条件是 `mastery_score > 0 **或** is_mistake=True`——后半句兜住「答了但全错」的题。实测过滤后平均掌握度 **0 → 87**。
2. **能力维度不能只靠知识点关键词硬匹配**。「集合」「微积分」「三角函数」这类真实知识点一个关键词都命中不了，维度会整片落空。改成关键词优先 + 题型兜底，保证每道练过的题都计入某个维度。

> **前端契约**：2026-09-11 前前后端字段名对不上——前端读 `cognitive_preference` / `mistake_map` / `growth_trajectory`，后端给的是 `cognitive_style` / `mistake_pattern`，第三个压根没算过，导致三块整块不显示。现在后端**两套名字都返回**（老名字给其它消费方，末尾「前端契约」块给 `ProfileCard.vue`）。改字段名时两边都要看。

---


### 5.8 消息中心


位于 `/message`，全部平台通知的聚合中心。**2026-10-07 整体重构过**，本节描述的是重构后的形态；
设计规格与取舍见 `message_center_design.md`。

#### 5.8.1 消息点注册表（全站唯一定义）

`backend/notification_registry.py` 定义 **66 个消息点 / 9 个大类**，一行一个 `_t(...)`：

| 大类 | 开关 | 语义色 |
|---|---|---|
| `chat` 好友消息 | `chat_enabled` | `--brand`（跟品牌色） |
| `social` 社区互动 | `social_enabled` | `#E6A23C` |
| `learning` 学习 | `learning_enabled` | `#67C23A` |
| `plan` 计划提醒 | `plan_reminder_enabled` | `#F56C6C` |
| `evaluation` 评估 | `evaluation_enabled` | `#8B5CF6` |
| `career` 学程 | `career_enabled` | `#F59E0B` |
| `todo` 待办 | `todo_enabled` | `#06B6D4` |
| `system` 系统消息 | `system_enabled` | `#64748B` |
| `admin` 管理 | `admin_enabled` | `#6366F1` |

- 组内每个消息点由大类色**派生**一个渐变色（`derive_color`）：色相 ±8°、明度 ±14%。
  **公式只有这一份实现**，前端与预览页都从 `GET /messages/registry` 取（`c1`/`c2`），不重写。
- 消息点三个修饰位：`aggregate`（同一 `(user, type, source_id)` 的未读并成一行，`msg_count` 计条数）、
  `once`（一辈子只发一次）、`todo`（已读必须由处理动作驱动，看见不算）。
- **未注册的 type 会被 `notify()` 直接拒绝（KeyError）** —— 这是刻意的：改造前线上出现过
  `task_done` 这种「后端在写、前端没定义」的类型，在列表里显示成英文原文。

#### 5.8.2 写入唯一入口（`utils/notification.py`）

```python
await notify(to_user, notif_type, *, actor_id, actor_name, source_id,
             title, content, link, image_url, payload)
```

三条硬规矩（改造前三条全部违反，是这轮重构的主因）：

1. **失败必须抛**（`NotifyError`）。改造前 `_upsert_notification()` 的 PATCH 写了 `updated_at`
   而表里没这一列 → 每次 400 → 返回 False → **调用方不检查** → 私信通知静默失效两个月。
2. **类型必须注册**，未注册直接 `KeyError`。
3. **不许绕过**。时间胶囊、每日推荐原先各自拼 dict 插表，现在全部收编。

聚合实现是「先 INSERT，撞部分唯一索引（409）再改走 UPDATE」——不用 `ON CONFLICT`：
部分索引的谓词没法在 `ON CONFLICT` 里表达。

> ⚠️ **陷阱**：那个部分唯一索引建在 `(user_id, type, source_id) WHERE is_read=false`，
> **不看 `aggregate`**。给**非聚合**类型传 `source_id`，第二次撞索引时因为 `aggregate=false`
> **不走聚合回退、直接抛 `NotifyError`**。给一个点加 `source_id` 之前先看它是不是 aggregate。

**广播**（`notify_broadcast()`）是唯一的例外入口，目前只有公告用它：逐人走 `notify()` 是 2N 次
往返，会把管理员的发布按钮卡死，所以改成数组插入 + 查退订名单。它自己承担开关判断。
**除它之外，任何写入都必须走 `notify()`。**

> ⚠️ **老列还在，但 `notify()` 不写**：`notifications` 表建表时有
> `summary` / `image_url` / `action_label` / `action_link` 四列。全站统一走 **`link`** ——
> 这四列在每一行上都是空的。2026-10-08 卡片按钮「点了没反应」，根因就是读的是 `action_link`。

> 🚨 **部署必看**：`notifications.type` 上曾有建表时留下的**类型白名单 CHECK**。
> 消息中心改造引入的 66 个新类型（`组.动作` 形式）**一条都插不进去**，报 PostgREST `23514`
> （check_violation）。2026-10-08 已用 `sql/notifications_drop_stale_type_check.sql` 删除。
> **在没跑过这个脚本的库上，整个消息中心一条通知都发不出来。**

#### 5.8.3 已读的三条路径

| 路径 | 触发 | 覆盖 |
|---|---|---|
| A | 点开某条 → 看详情 | 非待办类型 |
| B | **走到目标页面即已读**（全局路由守卫 `afterEach` → `PUT /messages/read-by-route`） | 一处覆盖全部；**`system` / `todo` 两组不参与** |
| C | 直接标记（单条 / 按组 / 按类型 / 全部） | 手动 |

**待办型**（好友请求、题集分享、举报队列…）：打开详情**不算**已读，点了处理动作才算 ——
否则角标没了事还在。

#### 5.8.4 每日学习推荐（三合一 + 独立学习页）

一条 `learning.daily_rec` 消息 = **一套可直接执行的任务**（学习内容 + 题目 + 视频）。

- **payload**（存 `notifications.payload` jsonb）：
  ```jsonc
  {
    "content":   { "title", "kp_id", "minutes", "basis", "sections"? },
    "questions": [ { "qid", "stem", "type", "difficulty", "syllabus_id" } ],
    "video":     { "video_id", "title", "duration", "duration_sec", "state" } | null,
    "progress":  { "content": false, "questions": false, "video": false }
  }
  ```
  ⚠️ `questions[].syllabus_id` **必须有**：题库 18,711 题里 **497 个 id 横跨多库**，
  做题端靠它定位题目，不带就会跨库猜 —— **拿 A 科目的题判 B 科目的分**。
  ⚠️ `content.sections`（正文）**不在发送时生成**（太贵），首次打开学习页时按需生成并**写回 payload**（幂等）。
- **入口（两个，进的是同一个页面）**：
  - 首页右栏「**小基推荐**」卡片（`components/XiaojiCall.vue`）—— 卡片和消息中心读的是**同一行数据**
  - 消息中心那条的详情 →「去学习」
- **落点**：`/daily-learn/:id?`（`views/DailyLearn.vue`，2026-10-08 新建）。
  不带 id 取最新一条 —— 因为 `notify()` 是先 INSERT 才拿得到 row id，link 在插入时就得定。
- **做题**：走无计划链路 `POST /subject-plan/practice/submit`（`plan_id` 为空），
  作答照常写 `question_records` 与掌握度（`user_kp_mastery` 里 `plan_id is null` 那一桶）。
- **视频只做「命中复用」，绝不排产**（`video_gen.find_ready_video`，纯只读）——
  一次给全体用户排产会把 worker 压垮。命中不到就那一块空着。
- **空则不发**：题目与视频**至少得有一块**，否则当天不发（宁缺毋滥）。
- **推荐依据**可配（`daily_rec_source`）：`mix` 结合 / `profile` 按我的资料 / `history` 按做题记录，
  带两条回落规则（否则新用户选了 `history` 会永远收不到）。

#### 5.8.5 每日生成与定时（`services/daily_generator.py` + `daily_scheduler.py`）

**两个生成逻辑**，各有自己的开关与发送时间：

| | 消息点 | 开关 | 时间键 | 默认 |
|---|---|---|---|---|
| 每日学习推荐 | `learning.daily_rec` | `daily_rec_enabled` | `daily_rec_time` | 08:00 |
| 每日总结 | `learning.daily_summary` | `daily_summary_enabled` | `daily_summary_time` | 07:00 |

- **调度是轮询不是定点**：`services/daily_scheduler.py` 每 **10 分钟**醒来一次，把
  「开着开关 + 到点了 + 今天还没生成」的用户挑出来生成。发送时间是**每用户自己设的**，
  全局定时器表达不了；用 `>=` 而不是 `==`，服务器重启期间错过的时间点下一轮能补上。
- **按天去重**：生成前先查 `notifications` 今天有没有（`has_today`）——
  既省 LLM，又避开「非聚合类型撞唯一索引直接抛」那个坑。
- **手动生成**：`POST /daily-learn/generate`（首页推荐卡空态里的「生成今日推荐」按钮）。
  `force` 只忽略发送时间，**去重照旧** —— 点几次都安全。
- 两个默认值只在 `utils/notification.DEFAULT_SETTINGS` 里定义**一份**，
  设置页与调度器都从那儿取（曾经两处各硬编码一份，导致「设置页显示 08:00、后台按随时发」）。

学习页的接口（`routers/daily_learn.py`，前缀 `/daily-learn`）：

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/latest` | 我最新的一条推荐（卡片不带 id 时走这条；没有返回 `null` 而非 404） |
| GET | `/{id}` | 指定某一条 |
| GET | `/{id}/questions` | 完整题面（payload 里只存 120 字 stem 摘要）。**按每道题自己的 `syllabus_id` 取** |
| POST | `/{id}/content` | 生成/返回学习正文，**幂等**（已有 `sections` 就直出不重烧 LLM） |
| PUT | `/{id}/progress` | 标记某一块做完；三块齐 → 置 `handled_at`；第一次动就整条已读 |
| POST | `/generate` | **手动生成今天的推荐**（首页卡片空态那个按钮）。忽略发送时间，**不去重** |

#### 5.8.6 角标、轮询与接口

- **角标只有一个来源**：`GET /messages/badges`。侧边栏、边缘转盘、首页顶栏、
  浏览器标题（`(N) 基智…`）全部用它。改造前有三套算法（`unread/summary`、`sidebar-badges`、
  前端直接 fetch 公告），数字必然对不上。
- 30 秒轮询一次；返回 `{total, groups:{chat,social,learning,…}}`，前端按大类归并
  （「社区」入口 = chat + social）。
- 首页顶栏右侧的「消息中心」键（`XiaojiCall.vue`，2026-10-08 加的第 6 个键）也带这个角标。
- 主要接口（`routers/message_center.py`，前缀 `/messages`）：
  列表 `GET ""` · 角标 `/badges` · 注册表 `/registry` · 详情 `GET /{id}` ·
  已读 `PUT /{id}/read` `/read` `/read-by-route` · 待办 `PUT /{id}/handled` ·
  删除 `DELETE /{id}` `DELETE ""` · 设置 `GET/PUT /settings`。

#### 5.8.7 设置

**唯一入口是设置页**（`/settings`，消息中心的齿轮跳过去）。九个大类开关 +
两个独立项（每日学习推荐、每日总结）+ 免打扰时段 + 推荐依据三选一。
存储于 `notification_settings` 表；读不到时回落 `DEFAULT_SETTINGS`（宁可多发，用户能关）。

> 改造前同一套设置在设置页和消息中心齿轮面板**各写一遍**（同一张表、同一批键），
> 改一处另一处不同步；而且**后端没有任何代码读这些开关**，开关全是装饰。


#### 5.8.8 详情：七种形态（2026-10-08）

点开一条消息看到的详情体**不再是「一个模子」**，按内容归成七种形态。

**关键约束**：不能 66 个消息点各写一套模板 —— 那会毁掉「加一个消息点 = 注册表加一行、
前端零改动」这条契约（见 5.8.1）。所以**形态由后端从注册表已有的标志推导**
（`notification_registry._shape_of`），前端只认形态名（`GET /messages/registry` 的 `shape`）：

| 形态 | 判据 | 渲染 |
|---|---|---|
| `rec` | `payload_schema == daily_rec` | 三块预览 + 正文 + 通栏「去学习」 |
| `summary` | `payload_schema == daily_summary` | 数字卡片 + 知识点标签 + 三段文字。⚠️ 2026-10-16 起 `stats` 是**列表** `[{label,value,unit,hint}]`（张数由后端定，**取不到的指标不放卡而不是填 0**），新增 `prose_source`（ai/template/mixed）与 `bucket`；老通知仍是对象形状 `{questions,mastery}`，前端两种都认 |
| `actors` | `aggregate` | 大号数字 + 带头像圆点的名字标签 + 正文 |
| `todo` | `todo` | 「处理完才算已读」提示条 + 正文 |
| `notice` | `group == system` | 图标 + 类型名 + 正文 |
| `celebrate` | `group == career` | 居中大徽章 + 居中正文 |
| `plain` | 其余 | 分段正文（兜底） |

⚠️ **顺序有意义**：先看 payload，再看 `aggregate` / `todo`，最后按大类兜底。
⚠️ 注册表里可**逐条覆写**（`_t(..., shape="...")`）。
⚠️ 正文**按空行切成 `<p>`** 渲染 —— 直接 `{{ content }}` 会因为没有 `white-space`
把模型写的 `\n\n` 折叠成空格、多段并成一段（2026-10-08 修）。

> ⚠️ **不给用户看的，就别显示**：详情里原本有一块「类型 / 点击去向 / 已读规则」，
> 列表每行下面还有一个原始类型键（`learning.daily_rec` 这种）—— 都是排查用的，已删。

#### 5.8.9 桌面通知（2026-10-08）

新消息到达时弹通知，**两个通道**：

| 窗口状态 | 弹在哪 | 实现 |
|---|---|---|
| **主界面在前台** | **上部分居中** | 页内长条（自渲染 DOM，**不是 `ElNotification`**） |
| **最小化 / 切到别的标签** | **右下角** | 系统通知 `new Notification`，位置**由操作系统摆** |
| 应用完全没打开 | ❌ | **做不到** —— 需要后端推送通道（Web Push / 厂商通道） |

- **长条**：宽而扁（620px），照消息中心列表行做 —— 左侧 3px 竖色条 + 方形图标 +
  标题/时间一行 + 摘要一行。毛玻璃：62% 不透明 + `blur(30px) saturate(1.7)` + 亮边。
- **同一时刻只有一条**，新的顶掉旧的（队列），总高度恒定。
  ⚠️ 正因为 `ElNotification` **只会往下堆**，才弃用它自己渲染。
- 停留 3 秒、右上角可叉、**点它进消息中心看详情**（`/message?open=<id>`）。
- ⚠️ **系统通知要授权**，且浏览器**要求用户手势** → 挂在第一次点击上申请。
  **没授权不静默丢弃**，退回「攒着，切回来累计弹一条」。
- 两条抑制规则：**正在消息中心页面时不弹**（用户正看着）；**免打扰时段（`dnd_start`/`dnd_end`）不弹**。

#### 5.8.10 帮助中心 Q&A

> （编号说明：本节原为 5.8.7，2026-10-08 重写 §5.8 时新增了「设置」「详情形态」「桌面通知」
> 三节，顺延至此。帮助中心本身与消息中心无直接关系，是历史编号。）

`frontend/src/components/QAPage.vue` — 7 分类 29 条 FAQ：
- 入门指南(4) / 学科计划(7) / 资源库(6) / 学程(6) / 社区(5) / 账号(4) / API(4)
- 每 FAQ 含标题 + 分步解答 + 跳转按钮
- 搜索过滤（匹配标题+内容）
- 底部在线提问表单 → 图片上传 → `POST /qa/submit` → 邮件通知全部管理员（紫色主题、图片内嵌、Reply-To 指向提问人）

> **Flutter 迁移（2026-12-07）**：App 帮助中心提问表单支持一张图（≤10MB），提交 `has_image=true` + `image_data` data URL；只发图不写字时问题记为「（图片提问）」。预览与移除在表单内完成，不做存储上传。

#### 5.8.11 邮件通知（2026-10-17 改版）

- 统一入口：`backend/utils/email.py`；SMTP_SSL 465（阿里云 DirectMail `smtpdm.aliyun.com`），
  发件人显示「基智」，默认 Reply-To 为管理员邮箱。
- 验证码：`send_verification_code_email()`，HTML 验证码卡片 + 纯文本备用。
- 管理员通知：反馈青 `#0f9f8f`、举报红 `#e5484d`、Q&A 紫 `#7c5cff` 三套 HTML；
  含处理提醒、状态徽章、键值信息卡、正文块与后台直达按钮；Q&A 图片以 CID 内嵌。
- 收件人：`get_admin_emails()` 从 `profiles` 取 `role in (admin, super_admin)` 或
  `is_admin=true` 且未停用的账号，按邮箱去重后逐个发送；数据库查询失败回落
  `EMAIL_RECEIVER`。反馈/举报走 `send_email_to_admins()`，Q&A 走
  `smtp_send_to_admins()` 复用同一 MIME 消息。
- 安全与兼容：用户输入全部 HTML 转义；纯文本备用版包含提醒和后台链接；浅色底使用
  实色混色而非 `rgba()`，兼容不支持 `rgba` 的邮件客户端。
- 2026-10-17 实测：三类通知 × 3 名管理员 **9/9** 成功；公告邮件 **13/13** 唯一真实
  邮箱成功；站内公告广播 **23/23** 用户。

---


### 5.9 工具箱


侧边栏"工具"区图标点击 → 侧边栏内滑出工具面板（面板逻辑内置于 `Sidebar.vue`；原独立组件 `Workbench.vue` 已于 2026-08-17 死代码清理时删除）。所有工具数据存储在 Supabase 独立表中，每个用户一行，核心数据以 JSONB 列存储。API 前缀 `/tools`（`backend/routers/tools.py`, 339 行）。

#### 5.9.0 整体架构

```
工具箱数据架构
═══════════════════════════════════════════════════════

  前端 Sidebar.vue 工具面板              后端 tools.py          Supabase
  ┌───────────────────┐    ┌──────────────────────────┐    ┌──────────┐
  │                   │    │                          │    │          │
  │ 打卡面板           │───→│ GET/POST /tools/checkin   │───→│ checkins │
  │ · 项目列表        │    │ · 查已有行 → PATCH/INSERT │    │ user_id  │
  │ · 进度条           │    │ · projects JSONB 列      │    │ projects │
  │ · 打卡按钮         │    │ · 数据在客户端直接操作    │    │ JSONB    │
  │                   │    │                          │    │          │
  │ 倒计时面板         │───→│ GET/POST /tools/countdown │───→│countdowns│
  │ · 事件列表        │    │ · 查已有行 → PATCH/INSERT │    │ user_id  │
  │ · 剩余天数         │    │ · events JSONB 列        │    │ events   │
  │                   │    │                          │    │ JSONB    │
  │ 计时器面板         │───→│ GET/POST /tools/timer     │───→│ timers   │
  │ · 倒计时/正计时    │    │ · 查已有行 → PATCH/INSERT │    │ user_id  │
  │ · 模板列表         │    │ · timers JSONB 列        │    │ timers   │
  │                   │    │                          │    │ JSONB    │
  │ 学习日志面板       │───→│ GET/POST/DELETE           │───→│learning_ │
  │ · 按天分组        │    │   /tools/learning-logs    │    │ logs     │
  │ · 删除/清空        │    │                          │    │ user_id  │
  │                   │    │                          │    │ data     │
  │ 学情报告面板       │───→│ GET /tools/report         │───→│ JSONB    │
  │ · 日志聚合+打卡    │    │ · 并发查 3 表 → 聚合     │    │          │
  └───────────────────┘    └──────────────────────────┘    └──────────┘

通用数据模式（所有工具共用）：
═══════════════════════════════════════════════════════

  读操作: GET /tools/{模块}/{user_id}
     → 查 Supabase WHERE user_id=eq.{uid}&select={jsonb_col}
     → 存在: 返回 jsonb_col 内容
     → 不存在: 返回空数组/空对象

  写操作: POST /tools/{模块}/{user_id}  { body }
     → 查 Supabase WHERE user_id=eq.{uid}
     → 存在: PATCH 更新 jsonb_col
     → 不存在: INSERT { user_id, jsonb_col }
     → → 失败 → HTTP 400 + 详情

  认证: 所有端点要求 Bearer token + verify_user_match()
```

#### 5.9.1 打卡

**数据结构**（Supabase `checkins` 表，每用户一行）：
```json
{
  "user_id": "uuid",
  "projects": [
    {
      "id": "proj_1712345678",
      "name": "每日背单词",
      "target_days": 30,
      "completed_days": 12,
      "last_checkin": "2026-08-03",
      "created_at": "2026-07-15T10:30:00"
    }
  ]
}
```

**防重复打卡逻辑**（前端）：
```javascript
function canCheckin(project) {
  const today = new Date().toISOString().slice(0, 10) // "2026-08-04"
  return project.last_checkin !== today
}

function doCheckin(project) {
  if (!canCheckin(project)) {
    ElMessage.warning('今日已打卡')  // ← 按钮变灰 + toast 提示
    return
  }
  project.completed_days += 1
  project.last_checkin = new Date().toISOString().slice(0, 10)
  saveProjects()  // → POST /tools/checkin/{user_id}
  recordAction('checkin')  // → 通知学程系统
}
```

**进度条渲染**：
```javascript
progressPercent = Math.min(100, (project.completed_days / project.target_days) * 100)
// 色阶: 红(<25%) → 黄(<50%) → 蓝(<75%) → 绿(≥75%) → 金(100%)
```

**打卡与学程联动**：
```
打卡 → recordAction('checkin')
  → 更新 user_actions 表
  → 触发每日任务检查 (checkin_3/7/30 累计天数)
  → 触发成就检查 (first_checkin / checkin_7 / checkin_30)
```

#### 5.9.2 倒计时

**数据结构**（Supabase `countdowns` 表）：
```json
{
  "events": [
    {
      "id": "evt_1712345678",
      "name": "CET-4 考试",
      "target_date": "2026-12-14",
      "created_at": "2026-07-15T10:30:00"
    }
  ]
}
```

**剩余天数计算**（前端实时）：
```javascript
function getRemainingDays(targetDate) {
  const now = new Date()
  const target = new Date(targetDate)
  const diffMs = target.getTime() - now.getTime()
  const diffDays = Math.ceil(diffMs / (1000 * 60 * 60 * 24))
  if (diffDays < 0) return '已结束'
  if (diffDays === 0) return '今天'
  if (diffDays === 1) return '明天'
  return `剩余 ${diffDays} 天`
}
```

**排序**：按 `target_date` 升序（最近的事件排前面）。已结束事件降低透明度并移到列表末尾。

#### 5.9.3 计时器

**数据结构**（Supabase `timers` 表）：
```json
{
  "timers": [
    {
      "id": "tmpl_001",
      "name": "番茄钟 - 词汇练习",
      "mode": "countdown",     // "countdown" | "stopwatch"
      "minutes": 25,
      "is_template": true
    }
  ]
}
```

**两种模式对比**：

| 维度 | 倒计时 (countdown) | 正计时 (stopwatch) |
|------|-------------------|-------------------|
| 初始值 | 设定分钟 (1-180) | 00:00 |
| 方向 | 递减 → 00:00 | 递增 |
| 完成触发 | 倒计时归零 → "时间到"弹窗 | 用户手动点"完成" |
| 学习日志 | 不自动写（用户自己记录） | 自动写入 "学习了「任务名」X分Y秒" |
| 学程记录 | `recordAction('use_timer')` | `recordAction('timer_complete')` |
| 暂停/继续 | ✅ | ✅ |
| 模板功能 | 可保存为模板一键启动 | 可保存为模板一键启动 |

**计时器状态机**：
```
idle ──[开始]──→ running ──[暂停]──→ paused ──[继续]──→ running
                   │                                      │
                   │  [取消] → idle                       │  [完成] → done
                   │                                      │
                   └──────────────────────────────────────┘
```

**完成后的集成链**：
```
计时器完成
  ├─ recordAction('timer_complete') → 学程系统计入
  ├─ 自动写学习日志:
  │     keyword: "计时器 - {template_name or '学习'}"
  │     date: today
  │     → POST /tools/learning-logs/{user_id}
  └─ 前端 Toast： "✅ 已记录 X 分 Y 秒"
```

#### 5.9.4 学习日志

**数据结构**（Supabase `learning_logs` 表，每用户一行 `data` JSONB 列）：
```json
{
  "data": [
    {
      "id": "log_1722776400",
      "keyword": "阅读 - The Economist",
      "date": "2026-08-04",
      "created_at": "2026-08-04 14:30:22"
    },
    {
      "id": "log_1722776000", 
      "keyword": "计时器 - 番茄钟 - 词汇练习",
      "date": "2026-08-04",
      "created_at": "2026-08-04 11:15:00"
    }
  ]
}
```

**自动写入来源**：

| 来源 | 关键词格式 | 触发时机 |
|------|-----------|---------|
| 计时器完成 | `计时器 - {模板名称或"学习"}` | 正计时手动点"完成" |
| 学情报告查看 | `查看学情报告` | 进入 EvaluationReport 页面 |
| 对话摘要 | `/chat/summary` 返回的标签 | AI 对话完成后（仅 generate 意图） |

**前端展示逻辑**（`Sidebar.vue` 工具面板）：
```javascript
// 1. 按日期分组
const grouped = logs.reduce((acc, log) => {
  const date = log.date
  const label = date === today ? '今天' : date === yesterday ? '昨天' : date
  if (!acc[label]) acc[label] = []
  acc[label].push(log)
  return acc
}, {})

// 2. 每组内按 created_at 倒序
for (const group of Object.values(grouped)) {
  group.sort((a, b) => b.created_at.localeCompare(a.created_at))
}

// 3. 渲染: 日期标题 + 条目列表（时间 + 关键词 + 删除按钮）
```

**删除操作**：
- 单条删除：`DELETE /tools/learning-log?user_id=&log_id=` → 过滤掉该 id → PATCH 更新
- 全部清空：`DELETE /tools/learning-logs/{user_id}` → 删除整行

#### 5.9.5 学情报告（工具版）

`GET /tools/report/{user_id}` 聚合 3 个数据源：

```python
async def get_report(user_id: str):
    async with httpx.AsyncClient() as client:
        # 并发查询 3 个 Supabase 表
        # 1. learning_logs → 提取最近 50 条 → TOP20 关键词
        logs_res = await client.get(f"{SUPABASE_URL}/rest/v1/learning_logs?...")
        logs = logs_res.json()[0].get("data", [])
        keywords = list(set([log.get("keyword", "") for log in logs[-50:]]))[:20]

        # 2. checkins → 总打卡天数 + 项目数
        checkin_res = await client.get(f"{SUPABASE_URL}/rest/v1/checkins?...")
        projects = checkin_res.json()[0].get("projects", [])
        total_checkin_days = sum(p.get("completed_days", 0) for p in projects)

        # 3. countdowns → 活跃事件列表
        countdown_res = await client.get(f"{SUPABASE_URL}/rest/v1/countdowns?...")
        events = countdown_res.json()[0].get("events", [])

        return {
            "logs": logs[-30:],           # 最近 30 条日志
            "keywords": keywords,         # TOP20 关键词
            "total_checkin_days": total_checkin_days,
            "project_count": len(projects),
            "events": events              # 所有倒计时事件
        }
```

**前端展示格式**（纯文本块）：
```
📊 学情报告
────────────────────────────
📝 学习关键词 (TOP20)
词汇练习, 阅读训练, 语法, 写作, ...

✅ 打卡统计
累计打卡 127 天 · 进行中项目 3 个
1. 每日背单词 12/30天 (40%)
2. 每天阅读 8/21天 (38%)
3. CET-4冲刺 30/60天 (50%)

⏰ 倒计时事件
· CET-4 考试 — 剩余 132 天
· 期末考 — 剩余 45 天
```

#### 5.9.6 API 端点汇总

| 方法 | 端点 | 说明 | 数据列 |
|------|------|------|--------|
| GET | `/tools/checkin/{user_id}` | 获取打卡项目 | `checkins.projects` |
| POST | `/tools/checkin/{user_id}` | 保存打卡项目 (upsert) | `checkins.projects` |
| GET | `/tools/countdown/{user_id}` | 获取倒计时事件 | `countdowns.events` |
| POST | `/tools/countdown/{user_id}` | 保存倒计时事件 (upsert) | `countdowns.events` |
| GET | `/tools/timer/{user_id}` | 获取计时器模板 | `timers.timers` |
| POST | `/tools/timer/{user_id}` | 保存计时器模板 (upsert) | `timers.timers` |
| GET | `/tools/learning-logs/{user_id}` | 获取学习日志 | `learning_logs.data` |
| POST | `/tools/learning-logs/{user_id}` | 添加日志条目 | `learning_logs.data` |
| DELETE | `/tools/learning-logs/{user_id}` | 清空日志 | `learning_logs` (整行) |
| DELETE | `/tools/learning-log?user_id=&log_id=` | 删除单条日志 | `learning_logs.data` |
| GET | `/tools/report/{user_id}` | 生成学情报告 | 聚合 3 表 |

#### 5.9.7 通用 Upsert 模式

所有工具写操作遵循相同的 upsert 模式：

```python
# 通用模式: 读 → 判断存在 → 更新或插入
async def upsert_tool_data(table: str, user_id: str, 
                           json_col: str, new_data: list):
    headers = get_supabase_headers()
    
    async with httpx.AsyncClient() as client:
        # Step 1: 检查是否存在
        check_url = f"{SUPABASE_URL}/rest/v1/{table}?user_id=eq.{user_id}"
        check_res = await client.get(check_url, headers=headers)
        
        if check_res.status_code == 200 and check_res.json():
            # Step 2a: 存在 → PATCH 更新
            update_url = f"{SUPABASE_URL}/rest/v1/{table}?user_id=eq.{user_id}"
            res = await client.patch(update_url, headers=headers,
                                     json={json_col: new_data})
        else:
            # Step 2b: 不存在 → INSERT
            insert_url = f"{SUPABASE_URL}/rest/v1/{table}"
            res = await client.post(insert_url, headers=headers,
                                    json={"user_id": user_id, json_col: new_data})
        
        # Step 3: 检查结果
        if res.status_code not in [200, 201, 204]:
            raise HTTPException(400, f"保存失败: {res.text}")
        
        return {"success": True}
```

**设计考量**：
- JSONB 单列存储简化了表结构（不需要为每个工具项目建独立表）
- 但 JSONB 不支持 Supabase 的行级更新（必须整列读写），适合单用户数据量小的场景
- 每个用户每个工具仅 1 行，PATCH 操作不会产生冲突
- 30 秒轮询保证多端数据同步

---


### 5.10 API 模型中心（预览形式）


位于 `/api-center`，以**模型画廊 + 示例预览**的形式展示平台 AI 能力背后的各模型。当前所有 AI 调用统一走后端 `.env` 中的平台官方 Key，页面上的自配 Key 仅为演示预留；**后期规划切换为「用户自带 Key 优先、平台 Key 兜底」**。

#### 5.10.1 页面结构与预览形式

**页面结构**：返回按钮 → 页头 → 概览条（已接入平台 x/6 · 文本主力 · 视觉模型 · 语音/视频）→ 模型画廊（6 张卡片）→ 底部提示（语音输入走浏览器内置能力 + Q&A 指南链接）。

**卡片结构**：徽章 + 名称 + 状态标（官方已接入 / 可自配 Key）+ 模型 ID + 能力标签 + 简介 + 预览区；点击卡片展开详情（官方模型显示接入说明，可自配模型显示 Key 表单）。

**预览形式（2026-08-23 改版，替代原纯文字块预览）**：

| 类型 | 卡片 | 表现 |
|------|------|------|
| 对话气泡 | DeepSeek V4.1 Flash / 智谱 GLM | 「我」提问气泡 + 小基头像回答气泡（`xiaoji_idle.png`）；展开卡片时打字机逐字重播，打字中头像切换 `xiaoji_speaking.png` + 闪烁光标 |
| 识图 | DeepSeek V4.1 Flash（原生多模态） | 左侧「示例题目截图」纸质 mockup（斜置仿拍照）+ 右侧小基解析气泡 |
| 语音 | 讯飞星火 | 播放按钮 → `POST /xiaoji/tts` 真实讯飞合成，base64 mp3 本地播放（取回后缓存复用）；播放中均衡器动画 + 实际时长 |
| 状态 | 阿里云千问 | 主链路 / 待命备用状态行 |
| 视频 | 腾讯云数字人 | 16:9 占位帧（渐变 + 播放按钮），点击提示占位中 |

#### 5.10.2 模型清单

| 卡片 | 厂商 | 模型 / 接口 | 接入方式 | 预览形式 | 用途 |
|------|------|------------|---------|---------|------|
| DeepSeek V4.1 Flash | DeepSeek | deepseek-flash（文本·思考默认关） | ✅ 官方 | 对话气泡+打字动画 | 全站文本主力：对话/规划/出题/批改/小基 |
| DeepSeek 识图 | DeepSeek | deepseek-flash（原生多模态，与文本同模型） | ✅ 官方 | 截图 mockup+解析气泡 | 图片理解/拍题识别/小基识图 |
| 阿里云千问 | 阿里云百炼 | qwen-flash / qwen3.8-flash 等 | ✅ 官方 | 状态行 | 视频脚本 · 识图 · 语音合成 · 对话备用 |
| 讯飞星火 | 科大讯飞 | ASR / TTS 接口 | ✅ 官方 | 可播放真实合成语音 | 小基语音对话 |
| 腾讯云数字人 | 腾讯云 | 数字人视频生成 | ⬜ 可自配 Key | 视频占位帧 | 每日任务视频推送（占位中） |
| 智谱 GLM | 智谱 AI | GLM 系列 | ⬜ 可自配 Key | 对话气泡+打字动画 | 出题备用通道 |

#### 5.10.3 自配 Key（演示）

腾讯云数字人、智谱 GLM 两张卡展开后可填写自己的凭证（SecretId/SecretKey、API Key），保存到浏览器 `localStorage`（key: `apicenter-keys`）。**目前仅作演示**：实际 AI 调用仍走后端 `.env` 官方 Key，页面注明「留作备用通道」；后期接入后端存储后，此表单直接对接用户 Key 保存接口。

#### 5.10.4 后期规划：用户自带 Key

**定位**：当前全部 AI 调用使用平台官方 Key。后期允许用户在模型卡上配置自己的 Key——**用户个人 Key 优先、平台 Key 兜底**（未配置或调用失败时自动回落平台 Key）。


```
POST /chat/send 时的 Provider 路由决策树：
═══════════════════════════════════════════════════

请求进入
  │
  ├─ 检查 user_api_keys 表 (user_id 匹配)
  │   │
  │   ├─ chat_provider = "deepseek" AND chat_api_key 非空
  │   │   → 用户自己的 Key
  │   │
  │   ├─ chat_provider = "qwen" AND chat_api_key 非空
  │   │   → 使用 DeepSeekClient(personal_key).chat_stream()
  │   │
  │   ├─ chat_provider = "zhipu" AND chat_api_key 非空
  │   │   → 使用 ZhipuClient(personal_key).chat_stream()
  │   │
  │   └─ 未配置 OR 用户选择"平台默认"
  │       → 使用平台统一 DEEPSEEK_API_KEY (环境变量)
  │
  └─ 用户个人 key 调用失败
      → 自动降级到平台 key（如可用）
      → 返回 warning: "您的个人key调用失败，已切换为平台默认"
```

**降级优先级**：用户个人 key > 平台共享 key > 返回错误提示

**凭证安全模型**：

```
存储安全（Supabase RLS）：
┌─────────────────────────────────────────────────────┐
│ user_api_keys 表 RLS 策略                            │
│                                                     │
│ SELECT: auth.uid() = user_id   ← 只能读自己的       │
│ INSERT: auth.uid() = user_id   ← 只能为自己创建     │
│ UPDATE: auth.uid() = user_id   ← 只能改自己的       │
│ DELETE: auth.uid() = user_id   ← 只能删自己的       │
│                                                     │
│ 管理员: service_role 绕过 RLS（后端 service_key）    │
│         但管理员端点不做任何 key 查看操作             │
└─────────────────────────────────────────────────────┘

传输安全：
- HTTPS 加密传输（生产环境）
- 前端输入框 password 类型掩码
- 后端日志脱敏：API Key 只记录前 4 位 + 后 4 位，中间用 *** 替代
- 验证端点不返回完整 key，仅返回 { valid: true/false }

存储加密（建议）：
- 生产环境建议对 api_key 列启用 Supabase Vault 加密
- 或应用层 AES-256-GCM 加密后再写入
```

**规划中的数据库设计（user_api_keys）**：

```sql
CREATE TABLE IF NOT EXISTS user_api_keys (
    user_id UUID PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
    -- 对话
    chat_provider TEXT DEFAULT 'platform',    -- 'platform' | 'deepseek' | 'qwen' | 'zhipu'
    chat_api_key TEXT,
    -- 图片理解
    vision_provider TEXT DEFAULT 'platform',
    vision_api_key TEXT,
    vision_endpoint_id TEXT,
    -- 题目生成
    generate_provider TEXT DEFAULT 'platform',
    generate_api_key TEXT,
    -- 学习评估
    evaluate_provider TEXT DEFAULT 'platform',
    evaluate_api_key TEXT,
    -- 视频推荐
    video_secret_id TEXT,
    video_secret_key TEXT,
    video_region TEXT DEFAULT 'ap-shanghai',
    -- 视频通话
    voice_appid TEXT,
    voice_api_key TEXT,
    voice_api_secret TEXT,
    -- 元数据
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

**规划中的后端 API 端点**：

| 方法 | 端点 | 说明 | 认证 |
|------|------|------|------|
| GET | `/api-center/keys/{user_id}` | 获取用户配置（敏感字段脱敏：`sk-***x1y2`） | 是 |
| POST | `/api-center/keys/save` | 保存/更新配置 `{user_id, function_type, provider, api_key, ...}` | 是 |
| POST | `/api-center/keys/verify` | 验证凭证有效性 `{function_type, provider, api_key}` → 发起测试请求 | 是 |
| DELETE | `/api-center/keys/{user_id}/{function_type}` | 删除某功能的个人配置（回退到平台默认） | 是 |

**脱敏规则**：
```python
def mask_key(key: str) -> str:
    if not key or len(key) < 8:
        return "***"
    return key[:4] + "****" + key[-4:]  # sk-1***x1y2
```

#### 5.10.7 实现状态与规划

| 项 | 现状 | 后期 |
|------|------|------|
| AI 调用 | 全部走平台 `.env` 官方 Key | 用户配置后走个人 Key，未配置/失败自动回落平台 Key |
| 页面形式 | 模型画廊 + 示例预览（2026-08-23 改版） | 保持预览形式，自配卡接入真实保存/验证 |
| 凭证存储 | localStorage（仅演示） | Supabase `user_api_keys` + RLS + 掩码回显 |
| 语音预览 | 真实讯飞合成（缓存复用） | 沿用 |
| 视频推送 | 占位中 | 腾讯云数字人上线后启用 |

---
### 5.11 账号体系与登录


> **⚠️ 2026-09-28 账号模型重构 —— 本节前半部分是历史，已废弃。**
> 旧的「网页扫码登录 + 登录后绑定微信」整条链路**已删除**，原因见下。

#### 5.11.0 为什么去掉「扫码登录 + 账号绑定」（2026-09-28）

用户的原话是「个人开发，不是企业，不能直接绑微信」。查下来**对一半**：

| 能力 | 个人主体能不能做 |
|---|---|
| 小程序 `wx.login` 一键登录 | ✅ **能做**，不需要企业资质 |
| 网页 / APP 的微信登录（开放平台） | ❌ 要企业主体 + 300 元/年认证 |
| 公众号网页授权 | ❌ 个人订阅号没有这个接口权限 |
| UnionID 打通小程序 ↔ 网页 | ❌ 必须企业 |

**受限的只有网页/APP 那条**，而网页端当时是用**公众号测试号**兜的 ——
那是开发调试工具，不该上生产（`auth.py` 的注释里自己写着「请前往
mp.weixin.qq.com/debug 获取测试号」）。

于是定下：

- **小程序两条登录路径**：① 微信一键登录（**首次由后端直接建号**）② 邮箱/用户名 + 密码
- **不再做「绑定」**：原来的「微信登录 → need_bind → 绑定网页账号或注册」整条删掉
- **公众号测试号扫码整条删除**（后端删 4 个端点，路由 **22 → 18**）
- **扫码登录推迟到 Flutter App 出来之后**（用户明确：扫码那一端只做手机应用）

#### 5.11.1 小程序登录（当前实现）

| 端点 | 行为 |
|---|---|
| `POST /auth/wx-login` | 用 code 换 openid；**查不到就当场建号**（原来是返回 `need_bind`）。Admin API 建 auth 用户 + 写 profile |
| `POST /auth/set-credentials` | 补真实邮箱 + 密码，复用邮箱验证码。**只对占位邮箱账号开放** |
| `GET /auth/account-status` | 让客户端知道该显示「修改密码」还是「设置邮箱和密码」 |

**建号那条路做了三层防护**（这个项目在「静默失败」上吃的亏太多了）：

1. profile 写失败 → **回滚删掉刚建的 auth 用户**（不回滚的话，每次重试漏一个孤儿账号）
2. **回读校验 openid 真的落库** —— 它是这个账号唯一的找回凭据，
   INSERT 失败会报错但值被改写不会，**只有回读能发现**
3. 缺 `SUPABASE_SERVICE_ROLE_KEY` 直接 500，**不静默降级**

#### 5.11.2 ⚠️ 这里有个洞，以及不用「账号合并」的补法

微信建的号**没有邮箱密码** → 用户在网页/桌面/手机端**够不着它**，会导致学习数据分裂。

补法**不是**账号合并（那要迁移 `user_id`，是数据工程），而是**给账号补一把钥匙**：
微信建号后，在设置页可以补真实邮箱 + 密码。补完同一个账号到处都能登。

数据模型因此定为：**占位邮箱 `wx_{openid}@miniapp.local`**
（`.local` 是 RFC 6762 保留 TLD，永远不可投递）。

**设置页的「账号安全」按账号状态二选一** —— 这不是设计偏好，是**必须的**：
原来的「修改密码」表单第一步要输**当前密码**，而微信建号的用户根本不知道那个随机密码，
照原样加个入口就是把用户送进一个必然失败的表单。

#### 5.11.2b 向后兼容（当时特意确认过）

老版本小程序（已提审那个包）拿到 `need_bind: false` + `access_token` 会**直接登录成功**。
所以**不会出现「用户更新前完全登不进去」**。

#### 5.11.2c 已删除的端点（历史，勿再引用）

`GET /auth/wechat/qrcode`、`GET /auth/wechat/bind-qrcode`、`GET /auth/wechat/callback`、
`GET /auth/wechat/poll/{token}` —— 以及只服务于它们的 `_cleanup_expired` /
`_find_wechat_user` / `_bind_wechat_to_user`。网页端同步删掉 `Login.vue` 的扫码段、
`Settings.vue` 的「绑定微信」段、`api/auth.js` 与 `stores/auth.js` 里对应的 7 个函数。

> ⚠️ `/auth/wx-bind` 端点**还留着**（客户端已无调用）—— 删不删尚未决定。

#### 5.11.3 自签 JWT 双模认证（auth_middleware.py）

```python
async def get_current_user(authorization: str = Header(None)) -> str:
    token = authorization.replace("Bearer ", "").strip()

    # Step 1: 尝试自签 JWT (微信登录，本地零延迟)
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        user_id = payload.get("sub") or payload.get("user_id")
        if user_id: return user_id
    except ExpiredSignatureError: raise 401
    except InvalidTokenError: pass  # 继续 Step 2

    # Step 2: Supabase Auth 验证 (邮箱登录，需 HTTP 请求)
    res = await client.get(f"{SUPABASE_URL}/auth/v1/user", ...)
    if res.status_code == 200: return res.json()["id"]
    raise 401 或 503
```

**设计优势**：自签 JWT 本地验证，零网络延迟。Supabase 宕机时微信用户不受影响。

#### 5.11.4 小程序登录

`POST /auth/wx-login {code}` → `jscode2session` 换 openid → 自签 JWT 返回。用于 uni-app 微信小程序版（`D:/jizhi-miniapp`）。

#### 5.11.5 环境配置

```
WECHAT_WEB_APPID=wx888fb32157efcaf7      # 测试号 appid
WECHAT_WEB_SECRET=1ac2c63a416a205aa...   # 测试号 secret
BACKEND_EXTERNAL_URL=http://192.168.10.104 # 手机能访问的地址（无端口=80）
```

微信要求回调域名不含端口号 → 后端需监听 80 端口。测试号获取：https://mp.weixin.qq.com/debug/cgi-bin/sandbox?t=sandbox/login

#### 5.11.6 登录态管理与并发控制（当前实现）

| 场景 | 处理方式 |
|------|---------|
| 小程序重复点登录 | 前端按钮 loading；后端按 openid 唯一 —— 已存在直接返回该账号 JWT，**不会重复建号** |
| 建号中途失败 | profile 写失败 → **回滚删掉刚建的 auth 用户**（不回滚的话每次重试漏一个孤儿账号） |
| openid 被静默改写 | **回读校验** —— INSERT 失败会报错，但值被改写不会，**只有回读能发现** |
| 缺 `SUPABASE_SERVICE_ROLE_KEY` | 直接 500，**不静默降级**（否则拼出 `Bearer None`，比报错更难查） |
| 补邮箱密码中途失败 | **验证码不能被消耗**（已有测试守住这条重试安全性） |
| 同一账号多端同时登录 | 无冲突：JWT 无状态，各端各自持有 |

#### 5.11.7 错误处理矩阵（当前实现）

| 环节 | 错误 | 前端行为 | 恢复方式 |
|---|---|---|---|
| 小程序 `wx.login` | code 换 openid 失败 | Toast「微信登录失败」 | 重试 |
| 建号（首次登录） | profile 写失败 | 后端已回滚并返回 500 | 重试（**不会留下孤儿账号**） |
| 建号 | 缺 service key | 后端 500 + 日志 | **运维问题**，用户重试无用 |
| 补邮箱密码 | 邮箱已被占用 | Toast 明确提示 | 换一个邮箱 |
| 补邮箱密码 | 验证码错误 / 过期 | Toast | 重新发码 |
| 补邮箱密码 | 中途失败 | **验证码不消耗** | 直接重试 |
| 补邮箱密码 | 对非占位邮箱账号调用 | 后端拒绝 | 该账号应走「修改密码」而非「设置邮箱和密码」 |

> **已删除的轮询有限状态机**：原 `Login.vue` 里还有一套 2 秒轮询 / 5 分钟超时 /
> `{ready, bound, access_token}` 分支的 FSM，**随扫码登录一起删掉了**，本节不再保留。

#### 5.11.8 安全加固

**防冒用措施**：

| 威胁 | 缓解措施 |
|------|---------|
| 扫码即自动创建账号 | `login` 模式必须先有账号 → 在 profiles 中查 openid → 查不到返回 `bound: false` 不自动创建 |
| 二维码劫持（中间人替换） | state 参数 1:1 绑定 poll_token，state 匹配才更新 _poll_results |
| 暴力轮询（猜 poll_token） | poll_token 为 `secrets.token_urlsafe(32)` (256 位随机)，碰撞概率 ≈ 2⁻²⁵⁶ |
| 重放攻击 (旧 code) | 微信 code 一次性，且 5 分钟过期；`_state_map` 条目也有 180s TTL |
| openid 泄露 | 自签 JWT 不含 openid，仅含 user_id；profiles.wechat_openid 不暴露给前端 |

**自签 JWT 安全参数**：
```python
# JWT payload 结构
{
  "sub": "user-uuid-xxxx",        # 用户ID (唯一标识)
  "user_id": "user-uuid-xxxx",    # 冗余字段
  "nickname": "微信昵称",         # 展示用
  "avatar": "https://...",        # 微信头像URL
  "iat": 1722776400,              # 签发时间
  "exp": 1725368400,              # 过期时间 (720小时后)
  "type": "wechat_login"          # token类型标记
}

# 签名: HMAC-SHA256(JWT_SECRET, header.payload)
# key 长度: ≥256 bits (JWT_SECRET 至少 32 字符)
```

**日志脱敏**：
```python
# 微信回调日志中不记录 openid 明文
logger.info(f"微信回调: state={state[:8]}... poll_token={poll_token[:8]}...")
logger.info(f"微信用户: openid={openid[:4]}****{openid[-4:]}")
# 仅在调试模式记录完整字段 → 生产环境关闭 DEBUG 日志
```

#### 5.11.9 小程序登录差异

| 维度 | 网页版 (公众号测试号) | 小程序版 |
|------|---------------------|---------|
| 认证方式 | OAuth 2.0 授权码模式 | `wx.login()` → code → jscode2session |
| 用户标识字段 | `openid` (公众号 openid) | `openid` (小程序 openid) |
| UnionID | ✅ (同主体下公众号+小程序共享) | ✅ |
| API 端点 | `GET /auth/wechat/*` (多个) | `POST /auth/wx-login` (单个) |
| Token 签发 | 自签 JWT (HS256) | 自签 JWT (HS256) |
| 域名要求 | 回调域名不能含端口号 | 不要求（小程序请求走 wx.request） |
| 头像昵称获取 | OAuth scope `snsapi_userinfo` | `wx.getUserProfile()` (需用户主动触发) |

**小程序 code 换 session**：
```
POST /auth/wx-login { code: "061aBcDe..." }
  → POST https://api.weixin.qq.com/sns/jscode2session
     ?appid={WECHAT_MP_APPID}&secret={WECHAT_MP_SECRET}
     &js_code={code}&grant_type=authorization_code
  → 返回: { openid, session_key, unionid? }
  → 查/创建 profiles → 签发自签 JWT → 返回 { access_token, user }
```

#### 5.11.10 Flutter 冷启动封面（2026-12-10）

- `main.dart` 用 `_JzBootstrap` 启动闸门：`runApp` 后先显示 `SplashCover`，
  同时并行执行 `Session.restore / Settings.restore / loadPetPreference /
  ShortcutStore.loadLocal` 与最短 1.0s 品牌展示；完成后先让 App 在封面下
  完成第一帧，再 220ms 淡出。
- 封面只做品牌过渡，不显示进度条、转圈或定时推进的阶段文案；任一本地
  初始化失败也照常进入 App。
- 视觉：轻素描（AI 生成横 / 竖、浅 / 深四张 WebP：笔记本、书堆、台灯、
  铅笔、散页）+ 全屏毛玻璃（`BackdropFilter` 6px、半透明纸色、logo 柔光、
  四周暗角、顶部高光、底部压暗）；JZ logo 居中放大，手写体「基智」
  （Ma Shan Zheng 子集，OFL，仅 2 字）压在 logo 下；无 logo 卡片 / 边框；
  粒子只做透明度闪烁。
- 手机适配：竖版素描资产、390×844 无溢出用例；
  Android 原生启动页浅色纸页 / 深色夜读 + 居中 JZ logo
  （`launch_background.xml` 与 `values-v31` 系统启动页）；
  Windows 窗口底色随系统深浅色切换。
- 冷启动逻辑（2026-12-10 调整）：未登录不显示封面，直接到登录页；
  已登录冷启动显示封面 1.0s 后进主界面；登录成功后由登录页调用
  `AppSplash.play()`，在主界面之上再过渡一次封面。
  计时从封面第一帧画完后开始（`addPostFrameCallback`），避免手机首帧慢
  导致封面在首帧前过期；从后台恢复不重复；`flutter test` 215 项全过。
- 桌面窗口控制右上角（最小化左侧）新增「重启应用」：
  `window_chrome.dart` 先 `Process.start` 新进程、再 `windowManager.close()`
  旧进程；手机端无窗口控制键，不暴露该入口。

#### 5.11.11 忘记密码 / 重置密码（2026-12-10）

- 入口：App 登录页用户登录 Tab，「记住账号」右侧「忘记密码？」。
- App：`features/login/forgot_password_dialog.dart`：
  邮箱 → `POST /auth/send-code`（60s 倒计时）→ 验证码 → 新密码 / 确认 →
  `POST /auth/reset-password`；成功后回填登录邮箱并提示。
- 后端：`POST /auth/reset-password`，入参 `email / code / new_password`。
  - 与注册共用 `email_verification_codes`（一次性、10 分钟过期）；
  - 密码 6-72 位；限流 `reset:{ip}:{email}` 5 次 / 60 秒；
  - 先查 `profiles.email`，兜底翻 Supabase Auth Admin 用户表；
  - `service_role` 调 `PUT /auth/v1/admin/users/{id}` 改密码
    （`email_confirm=True`）；成功后才把验证码标 `used`。
- 部署：2026-12-10 已上线生产（API 337 → 338 条）；服务器备份
  `auth.py.bak-20261210-reset`。公网非法邮箱校验返回 400；
  未发真实验证码、未改任何账号密码。

#### 5.11.12 App 触感反馈与轻提示（2026-12-10）

- `core/haptics.dart`：`JzHaptics` + `HapticDriver`（System / Recording）。
  - 事件：选择 / 轻触 / 长按 / 成功 / 警告 / 失败 / 庆祝 / 消息；
  - 四档强度：关闭触感 / 轻 / 标准 / 强，按设备存 SharedPreferences；
  - 50ms 防抖；仅 Android/iOS 且前台；桌面 no-op；
  - 成功双轻、庆祝长震 + 双轻、AI 长任务（≥5s）用长任务节奏；
  - v1 只用系统 `HapticFeedback` 延迟脉冲，不引入 `vibration`。
- `core/jz_notice.dart`：`JzNotice` + `JzNoticeController` + `JzNoticeHost`。
  - 顶部毛玻璃长条，success / info / warning / error 四类；
  - 单条队列最多 3、同文案 2s 去重、自动消失进度条、动作/关闭；
  - `JzNoticeHost` 必须挂在 `MaterialApp.builder` 内（MediaQuery /
    Directionality / Theme）；放在裸 Stack 会构建失败。
- 接入：学程领取/全清/成就 → celebrate；登录/重置成功 → success；
  `JobWatcher` 首次 done → aiDone；Agent run 运行中→结束；计划预览、
  漫画节 ready；普通加载/轮询中间态/后台完成不震。
- 设置：通知设置之后的「触感反馈」区，四档 + 试一下。
- 验证：`flutter test` 215 项全过；真机设置页、轻提示顶部条与关闭已核对。

---


### 5.12 管理后台


位于 `/admin`，需 admin/super_admin 角色。深色侧边栏 + 内容区布局（`AdminLayout.vue`）。7 个子页面，22 个 API 端点，后端 `backend/routers/admin.py` (1,110 行)。

> **Flutter 迁移（2026-12-07，App 特点版）**：App 不做网页宽表的等比搬运，改为「工作台 + 待办收件箱 + 卡片列表」：`/admin` 工作台（KPI 可点、工具入口、待办角标）、`/admin/users`（搜索 / 状态 / 注册时间筛选、底部详情、封禁解封、超管设/撤管理员）、`/admin/inbox`（举报 / 反馈 / Q&A 三 Tab + 待处理筛选；举报支持驳回 / 标记 / 警告 / 删除内容 / 禁言 / 封禁）、`/admin/announcements`（增删改 + 上下线）、`/admin/logs`（只读 + 动作筛选）、`/admin/questions`（考纲 / 维度 / 题型 / 搜索、展开选项与解析、新增编辑删除，编辑保留原始 content 字段）、`/admin/security`（总览 KPI / 趋势 / 分布，安全事件筛选 + 分页，用户信誉查询与手动改分，信誉规则只读，生成审计 KPI / 分布 / 最近记录）、`/admin/videos`（统计、审核 / 重试 / 下架、举报处理、批量暖库）、`/admin/system`（题库量 / 考纲数 / API Key 状态，只读）、`/admin/plans`（跨用户只读计划列表 + 搜索 / 状态筛选 / 分页）；题库管理同时支持批量 JSON 导入。非 admin 访问 `/admin*` 由路由守卫送回首页，后端 `get_current_admin` 仍是最终闸门。至此网页端管理后台各页在 App 均有对应；所有管理页与弹层已补 390×844 手机宽度回归（举报处置动作单改为可滚动）。

#### 5.12.1 后端架构设计

```
admin.py 内部架构
═══════════════════════════════════════════════════════

  辅助函数层（可复用）
  ┌──────────────────────────────────────────────────┐
  │ _supabase_url(path, params)   → 构建 REST URL     │
  │ _supabase_get(path, params)   → GET + 管理员头    │
  │ _supabase_get_with_count()    → GET + count=exact │
  │ _supabase_post(path, body)    → POST + return=rep │
  │ _supabase_patch(path, body)   → PATCH + 管理员头  │
  └──────────────────────────────────────────────────┘
           │              │              │
           ▼              ▼              ▼
  ┌────────────┐ ┌────────────┐ ┌──────────────┐
  │ 仪表盘端点  │ │ 用户管理    │ │ 内容审核     │
  │ dashboard  │ │ users CRUD │ │ reports/     │
  │ 7项统计    │ │ 封禁/设管理│ │ feedback/qa  │
  └────────────┘ └────────────┘ └──────────────┘
           │              │              │
           ▼              ▼              ▼
  ┌────────────┐ ┌────────────┐ ┌──────────────┐
  │ 题库管理    │ │ 公告管理    │ │ 审计日志     │
  │ questions  │ │ announce-  │ │ audit_logs  │
  │ CRUD+导入  │ │ ments CRUD │ │ 查询+筛选    │
  └────────────┘ └────────────┘ └──────────────┘
```

**鉴权中间件链**：
```python
# 所有 /admin/* 端点依赖链
get_current_user()           # Step 1: JWT 验证（auth_middleware）
  → get_current_admin()      # Step 2: 查 profiles.role → admin/super_admin
    → get_current_super_admin()  # Step 3 (部分端点): role == 'super_admin'

# admin_middleware.py 关键逻辑
async def get_current_admin(current_user = Depends(get_current_user)):
    res = await client.get(
        f"{SUPABASE_URL}/rest/v1/profiles?id=eq.{current_user}&select=role,is_admin",
        headers=service_role_headers  # ← 用 service_role key 绕过 RLS
    )
    data = res.json()[0]
    role = data.get("role", "")
    is_admin = data.get("is_admin", False)
    
    if role not in ("admin", "super_admin") and not is_admin:
        raise HTTPException(403, "无权访问管理后台")
    return current_user
```

#### 5.12.2 功能全景

| 页面 | 路由 | 组件 | 核心功能 | 权限 |
|------|------|------|----------|------|
| 仪表盘 | `/admin` | AdminDashboard | **10 项统计卡片**（用户数/今日新增/待处理举报/待处理反馈/总计划数/题库总量 + AI 调用总数/今日调用/成功率/已接入生成点）。**每张卡都能点进对应详情页**；取数失败的指标显示 `—` 并弹横幅 | admin+ |
| 用户管理 | `/admin/users` | AdminUsers | 列表搜索/封禁/解封/详情弹窗/设管理员（仅超管可见）/注册时间筛选（`?days=` 深链） | admin+ |
| 学习计划 | `/admin/plans` | AdminPlans | 跨用户计划列表（**嵌入 profiles 显示昵称邮箱**）+ 按名称/学科搜 + 按状态筛 | admin+ |
| 内容审核 | `/admin/reports` | AdminReports | 举报/反馈/Q&A 三 Tab 审核 | admin+ |
| 题库管理 | `/admin/questions` | AdminQuestions | 题目 CRUD + 考纲选择器 + 维度/题型动态筛选 + 批量导入 JSON | admin+ |
| 公告管理 | `/admin/announcements` | AdminAnnouncements | 发布/编辑/下架 + 图片上传（Supabase Storage, ≤5MB）+ 预览 | admin+ |
| 操作日志 | `/admin/logs` | AdminLogs | 按操作类型筛选审计日志 | admin+ |

#### 5.12.3 仪表盘统计聚合算法

`GET /admin/dashboard` 用**一个内部 `count()` 闭包**顺序取 8 个指标
（2026-10-16 调整）：

```python
async def count(label, path, **params) -> int:
    """取一个 count=exact 计数。
    ⚠️ 失败**不返回 0 了事** —— 记日志 + 落进 errors，前端才能把
       「取不到」和「真的是 0」分开显示。见下面「errors 字段」。
    """
    r = await client.get(_supabase_url(path, select="*", limit="1", **params), headers=headers)
    if r.status_code not in (200, 206):
        errors[label] = f"上游 {r.status_code}"
        return 0
    return _safe_int_from_header(r)

total_users      = await count("用户总数",     "profiles")
today_new_users  = await count("今日新增用户", "profiles", created_at=f"gte.{today_str}")
pending_reports  = await count("待处理举报",   "content_reports", status="eq.pending")
pending_feedback = await count("待处理反馈",   "user_feedback",    status="eq.pending")
total_plans      = await count("总学习计划数", "subject_plans")
ai_calls_total   = await count("AI 调用总数",  "ai_generation_audit")
ai_calls_today   = await count("AI 今日调用",  "ai_generation_audit", created_at=f"gte.{today_str}")
ai_calls_ok      = await count("AI 调用成功数", "ai_generation_audit", status="eq.ok")
```

**为什么不是 `asyncio.gather`：** 8 个计数走的是同一个 `httpx.AsyncClient`，
串行反而更好定位是哪一个挂了（`count()` 的 `label` 就是为此存在的），
而这几个查询都是毫秒级、总量不到 100ms，并发收益可以忽略。

**「今日」按北京时间算**（`timezone(timedelta(hours=8))`）。
用 UTC 的话「今日新增」会在北京时间早上 8 点重置而不是零点。

**题库总量不走 Supabase**：它在本地 JSON（`local_question_bank.count()`），
所以不经过 `count()`、也不会失败。

**AI 指标来自 `ai_generation_audit`**（见 9.10 与「AI 调用埋点」一节）。
⚠️ **表没建时这三项会落进 `errors`** —— 这正是想要的：面板显示「取不到」，
而不是一个看着像「AI 从没被调用过」的 0。

**`ai_entry_points` 不是查库来的**，是 `utils/gen_audit.py` 里人工登记的常量：
覆盖率要回答的是「**应该**覆盖多少」，查库只能查出「已经记了多少」，那正是它要防的事。

**`errors` 字段**：`{指标名: 原因}`。前端 2026-10-16 起真的渲染它了
（取不到的指标显示 `—` 而不是 `0`，并弹一条橙色横幅列出原因）。
在此之前这个字段后端一直在返回、前端从没读过 —— 等于白留。

**count=exact 计数机制**：
```
Supabase REST API 默认不返回总数（分页性能考虑）。
加上 Prefer: count=exact 头后，响应头会包含：
  Content-Range: 0-0/19338
                           ↑ 总数
后端从 Content-Range 解析总数。
```

#### 5.12.4 三级角色体系

`profiles.role` 字段（TEXT），兼容旧 `is_admin` 布尔。

| 角色 | 标识 | 权限 |
|------|------|------|
| `super_admin` | `role = 'super_admin'` | 全部权限 + 可设/撤管理员 + 审计日志全量查看 |
| `admin` | `role = 'admin'` 或 `is_admin = true` | 管理用户和内容（举报/题库/公告），不能管其他管理员 |
| `user` | `role = 'user'` 或其他 | 无后台权限 |

**鉴权中间件**（admin_middleware.py）：
- `get_current_admin` → 查 `profiles` 的 `role` + `is_admin` → 403 拦截
- `get_current_super_admin` → 要求 `role == 'super_admin'`

**角色提升流程**：
```
超管操作: PUT /admin/users/{user_id}/admin { is_admin: true }
  → 后端:
    1. get_current_super_admin 验证
    2. UPDATE profiles SET role='admin' WHERE id=user_id
    3. write_audit_log('set_admin', 'user', user_id)
    4. 返回成功
  → 撤销: { is_admin: false } → role='user'
```

#### 5.12.5 题库批量导入流水线

`POST /admin/questions/import?syllabus_id=cet4`：

```
批量导入全链路
═══════════════════════════════════════════════════════

  管理员上传 JSON
  ┌──────────────────────────────┐
  │ {                            │
  │   "questions": [             │
  │     {                        │
  │       "category": "vocab",  │
  │       "question_type": "choice",
  │       "difficulty": 3,      │
  │       "content": {...},     │
  │       "answer": "A",        │
  │       ...                    │
  │     },                       │
  │     ...更多题目               │
  │   ]                          │
  │ }                            │
  └──────────┬───────────────────┘
             │
             ▼
  后端 admin.py
  ┌──────────────────────────────────────────────────────┐
  │                                                      │
  │ 1. 验证 json 格式                                     │
  │    try: data = json.loads(body)                       │
  │    → 不是有效 JSON → HTTP 400                         │
  │                                                      │
  │ 2. 提取 questions 数组                                │
  │    questions = data.get("questions", [data])          │
  │    → 空数组 → HTTP 400 "没有题目数据"                   │
  │                                                      │
  │ 3. 补充必要字段（每道题）                               │
  │    for q in questions:                                │
  │        q.setdefault("id", str(uuid.uuid4()))          │
  │        q.setdefault("source", "imported")             │
  │        # 分类/知识点/难度等字段不补充（要求用户提供）     │
  │                                                      │
  │ 4. 写入本地题库                                       │
  │    local_question_bank.add_questions(syllabus_id,     │
  │                                      questions)      │
  │    → 内部:                                            │
  │      bank["questions"].extend(questions)              │
  │      重建 index: {q["id"]: q}                         │
  │      save_bank_to_file(syllabus_id) → JSON 持久化     │
  │                                                      │
  │ 5. 审计日志                                          │
  │    write_audit_log(admin_id, "import_questions",      │
  │                    "question", syllabus_id,           │
  │                    {"count": len(questions)})          │
  │                                                      │
  │ 6. 返回                                              │
  │    { "imported": len(questions),                      │
  │      "total_in_bank": len(bank["questions"]) }        │
  └──────────────────────────────────────────────────────┘
```

**导入去重策略**：
```python
# local_question_bank.add_questions() 内部
existing_ids = set(bank["index"].keys())
new_questions = [q for q in questions if q["id"] not in existing_ids]
skipped = len(questions) - len(new_questions)
bank["questions"].extend(new_questions)
# 重建索引
bank["index"] = {q["id"]: q for q in bank["questions"]}
```

#### 5.12.6 审计日志（admin_audit_logs）

每次管理员操作自动调用 `write_audit_log(admin_id, action, target_type, target_id, detail)`：

| action | target_type | 触发场景 |
|--------|-------------|---------|
| `ban_user` / `unban_user` | `user` | 封禁/解封 |
| `set_admin` / `unset_admin` | `user` | 设/撤管理员（仅超管） |
| `create_question` / `update_question` / `delete_question` | `question` | 题库 CRUD |
| `import_questions` | `question` | 批量导入 |
| `resolve_report` | `report` | 处理举报 |
| `resolve_feedback` | `feedback` | 处理反馈 |
| `create_announcement` / `update_announcement` / `delete_announcement` | `announcement` | 公告管理 |
| `upload_image` | `image` | 图片上传 |

**非阻塞写入**：`try...except: pass`，日志失败不影响主操作。

```python
async def write_audit_log(admin_id, action, target_type, target_id, detail):
    try:
        # 获取管理员昵称（用于日志可读性）
        nick_res = await _supabase_get(
            "profiles",
            select="nickname",
            id=f"eq.{admin_id}"
        )
        nickname = nick_res[0].get("nickname", "") if nick_res else ""
        
        # 写入日志
        await _supabase_post("admin_audit_logs", {
            "admin_id": admin_id,
            "admin_nickname": nickname,
            "action": action,
            "target_type": target_type,
            "target_id": str(target_id),
            "detail": detail or {}
        })
    except Exception:
        pass  # ← 日志写入失败不抛异常，不影响主业务流程
```

**日志查询**：
```
GET /admin/logs?action=ban_user&page=1&page_size=20
→ SELECT * FROM admin_audit_logs
  WHERE action = 'ban_user'
  ORDER BY created_at DESC
  LIMIT 20 OFFSET 0
```

#### 5.12.7 管理员 API 完整参考（/admin 前缀）

| 方法 | 端点 | 说明 | 角色要求 |
|------|------|------|---------|
| GET | `/admin/dashboard` | 仪表盘 10 项统计（失败项进 `errors`，前端显示 `—`） | admin+ |
| GET | `/admin/users` | 用户列表（搜索/状态筛选/分页） | admin+ |
| GET | `/admin/users/{user_id}` | 用户详情 + 统计 | admin+ |
| PUT | `/admin/users/{user_id}/status` | 封禁/解封 `{is_active: bool}` | admin+ |
| PUT | `/admin/users/{user_id}/admin` | 设/撤管理员 `{is_admin: bool}` | super_admin |
| GET | `/admin/reports` | 举报列表（状态筛选/分页） | admin+ |
| PUT | `/admin/reports/{id}/resolve` | 处理举报 `{status, admin_note}` | admin+ |
| GET | `/admin/feedback` | 反馈列表 | admin+ |
| PUT | `/admin/feedback/{id}` | 处理反馈 `{admin_note}` | admin+ |
| GET | `/admin/qa` | Q&A 列表 | admin+ |
| PUT | `/admin/qa/{id}` | 处理 Q&A `{admin_note}` | admin+ |
| GET | `/admin/questions` | 题库列表（考纲/维度/题型筛选） | admin+ |
| GET | `/admin/questions/{id}` | 题目详情 | admin+ |
| POST | `/admin/questions` | 创建题目 | admin+ |
| PUT | `/admin/questions/{id}` | 更新题目 | admin+ |
| DELETE | `/admin/questions/{id}` | 删除题目 | admin+ |
| POST | `/admin/questions/import` | 批量导入 JSON | admin+ |
| GET | `/admin/announcements` | 公告全量 | admin+ |
| GET | `/admin/announcements/active` | 活跃公告（公开，免认证） | 无 |
| POST | `/admin/announcements` | 发布公告 | admin+ |
| PUT | `/admin/announcements/{id}` | 编辑公告 | admin+ |
| DELETE | `/admin/announcements/{id}` | 删除公告 | admin+ |
| POST | `/admin/upload-image` | 上传图片（PNG/JPEG/GIF/WebP, ≤5MB） | admin+ |
| GET | `/admin/logs` | 操作日志（按 action 筛选） | admin+ |
| GET | `/admin/settings` | 系统配置信息 | admin+ |

---


### 5.13 统一设置中心（Settings）

位于 `/settings`（2026-08-06 新增，2026-08-17 配合个人中心去重完善，2026-09-28 整合小基设置与快捷键）。将原本散落在 6 处的设置项统一收拢：侧边栏（主题/状态）、个人中心（昵称/密码）、引导页（学习偏好）、**小基设置**（2026-09-28 内嵌进来，原 `/xiaoji/settings` 改为重定向）、**快捷键**（2026-09-28 新增）、通知设置（原只有后端 API 无前端 UI）。

**全站只有这一处设置**：首页右上角的齿轮也指向 `/settings` —— 原来它指向 `/xiaoji/settings`，和左侧轮盘里的「设置」是两个页面，同一个东西两处维护。

#### 5.13.1 十大模块

| 模块 | 内容 | 数据来源 |
|------|------|---------|
| 个人信息 | 昵称 / 简介 / 头像上传 | `PUT /auth/update-nickname`、`/update-bio`、`POST /auth/upload-avatar/{id}` |
| 学习偏好 | 7 项下拉（阶段/年级/专业/目标/难度/讲解方式/每日时长） | `PUT /auth/update-learning-info` |
| 外观 | 主题定制四轴（2026-09-03 后无浅/深/跟随系统开关，明暗由**背景色亮度自动派生**）：**背景色 / 组件色(毛玻璃) / 主题色 / 字体色**（各带预设 + 高级 rgb 选色）；**预设一套**方案一键换四轴；**默认方案 = 深空蓝四轴**（新用户首次进入 + 恢复默认）；**实时预览小界面 + 适配度提醒**（5 组 WCAG 对比度加权百分比 + 逐项建议 + 自动调整字体色）；组件色经 `var(--surface)` 收编全站 500+ 白描层；**仅落地页跟随系统明暗、不可改**；**外观码**（2026-09-04）：四轴打包成可分享码（`JZ1-bg-surface-brand-字体档-校验`，官方套装为 `JZ1-space` 超短别名，校验防抄错）+/theme?code= 免登录直达预览一键应用 | themeStore（localStorage 缓存，`GET/PUT /auth/theme` 账号同步） |
| 隐私 | 在线 / 隐身 | `PUT /auth/status` |
| 通知设置 | 9 大类开关 + 每日推荐/总结（各带开关与时间）+ 免打扰 + 推荐依据 | `GET/PUT /messages/settings`（旧路径 `/community/notification-settings` 是重构前的） |
| 账号安全 | 修改密码。**微信绑定已删（2026-09-28）** —— 公众号测试号扫码整条移除，改由「微信建号 + 补邮箱密码」承担（见 5.11.2） | `PUT /auth/update-password`、`POST /auth/set-credentials` |
| 快捷键 | 25 个动作可改键；录制态 + 冲突提示；**跟随账号**（`user_shortcuts` 表） | `GET /auth/shortcuts/{user_id}`、`PUT /auth/shortcuts`（见 5.17） |
| 桌宠 | 显示开关 / 轮盘项开关 / 小基大小（滑杆）/ 开机自启。**仅桌面壳里出现**（网页版整块隐藏） | 壳的 `set_pet_visible` / `set_pet_prefs`、`plugin:autostart`（见 18.3） |
| AI 与 API | 跳转小基设置 + API 管理中心（链接卡） | `/xiaoji/settings`、`/api-center` |

> **Flutter 迁移（2026-12-07）**：App 设置 → 外观新增「生成外观码 / 导入外观码」。码格式与网页端 `appearanceCode.js` 完全一致（套装别名 `JZ1-space`、全量形、custom 9 段形、djb2 校验、宽容输入）；生成时同时给出 `https://www.jizhi-learn.com/theme?code=` 分享链接。导入后本机立即应用并尽力 `PUT /auth/theme` 同步账号（失败保留本机并提示）。网页端免登录 `/theme` 预览页本身未迁到 App。
| 关于 | 当前版本（读 `package.json` 的 version 字段；桌面壳里另有壳自己的版本号，问壳要）+ ICP 备案号（2026-09-02 新增，链工信部备案查询）+ 使用指引/帮助中心/开源文档入口（2026-08-24 新增） | 前端本地 + 壳的 `app_version` |

**Flutter 迁移（2026-12-03）**：App 端设置页补齐两项：

- **头像上传**：与网页同一个 `POST /auth/upload-avatar/{user_id}`（multipart `file`，
  ≤10MB）；后端裁成 200×200 PNG 存 Supabase `avatars` 桶并写
  `profiles.avatar_url`。上传成功后同步本地登录态，首页轮盘 / 个人中心 /
  社区头像一起刷新；失败保留原头像。Supabase 图片在校园网被 SNI 阻断时
  回退显示昵称首字。
- **小基设置**：独立页 `/xiaoji/settings`（设置 → AI 与 API 进入），
  与网页 `XiaojiSettings.vue` 共用 `xiaoji_config`：名称 / 主动问候 /
  `voice_enabled` / 语速 / 音量 / 音色 / 语气风格；读取
  `GET /xiaoji/config/{user_id}`、保存 `PUT /xiaoji/config/{user_id}`
  （字段级乐观更新，失败回滚）；音色来自 `GET /xiaoji/voice/list`，
  试听走 `POST /xiaoji/tts`。首页输入栏播报开关读取同一配置，
  手动切换后回写 `voice_enabled`。
- **快捷键自定义**：与网页同一套动作 id（15 个导航 + 全局搜索 / 回到对话），
  默认键定义在客户端；读取 `GET /auth/shortcuts/{user_id}`、
  保存 `PUT /auth/shortcuts`（`user_shortcuts` 表），本地另存
  `jizhi-shortcuts` 缓存。设置页支持录制改键、冲突提示、裸键二次确认、
  单项 / 全部恢复默认；全局分发器统一处理，输入框内不劫持裸键。
  首页原先硬编码的 Ctrl+K 已移除。
- **检查更新**：设置 → 关于 →「检查更新」，App 版本号在
  `lib/core/app_version.dart`；`GET /download/app/latest` 扫描
  `backend/static/downloads/JIZHI_APP_{version}_x64.zip`（版本只写在文件名里），
  返回 `{available, version, size_mb, url: /download/JIZHI-app.zip, filename}`；
  没有包 / 读不出版本时 `available=false`，客户端安静提示「已是最新」。
  发现新版弹窗确认后用系统浏览器打开下载；发布时把 Release 目录压成
  `JIZHI_APP_<version>_x64.zip` 放进 downloads 即可。
- 仍未接：登录设备管理。

**巡检 × 通知设置（2026-12-03）**：小基提醒不新增总开关，按通知设置
已有大类过滤——错题复习 / 好久没学 / 掌握度卡住跟随「学习」，
计划落后 / 考试倒计时跟随「计划提醒」，上传题待做跟随「待办」，
连击风险跟随「学程」，质检提醒跟随「系统消息」。投递（`run_for_user`）
与收件箱（`inbox`）都过滤；设置行缺失或字段为 None 按开启处理，
避免老用户收不到提醒。

#### 5.13.2 个人中心去重（Profile 信息展示页）

2026-08-17 重构：`Profile.vue` 重写为信息展示页 —— 头像 + 昵称/账号/邮箱只读展示、学习画像展示卡（含「重新填写偏好问卷」入口）、退出登录、「编辑资料与设置」按钮跳 `/settings`。所有编辑操作（头像/昵称/简介/密码/微信绑定）只保留设置中心一个入口，避免双入口维护与状态不一致。

### 5.14 智能体中心

位于 `/agent-center`（2026-08-22 硬编码预览版，2026-08-23 后端全量落地）。5 个核心智能体（对话 / 规划 / 生成 / 评估 / 小基）散落在 ~20 个触点，本模块把这些触点的行为数据聚合为「使用情况 + 效果指标」，并提供参数调节与**自动磨合**——不做模型微调，做参数自适应：行为数据（正确率/完成率/👍👎）→ 规则引擎自动微调 agent 参数 → 下次调用实时拼装生效。

数据原则：**每个数字要么解释学习效果、要么导向动作**；统计只是调整效果的证据。

#### 5.14.1 数据设计与触点清单

**原则：能用现有表就不建新表**。调用计数统一走 `user_actions`（action_type + metadata.touchpoint），效果指标统一走业务表（`plan_daily_tasks` / `question_records` / `exam_paper_records` / `generation_history` / `questions` / `question_sets` / `learning_logs` / `xiaoji_messages` / `user_kp_mastery` / `diagnosis_results` / `subject_plans` / `profile_card_settings` / `vocab_lookups` / `word_mastery`）。真正新建只有 2 张表 + 2 个补列（`backend/sql/agent_center_tables.sql`，可重复执行）：

| 对象 | 说明 |
|------|------|
| `agent_prefs` | 智能体参数持久化：UNIQUE(user_id, agent_key, param_key)，`param_value` JSONB，`auto_managed` 自动托管开关（开启后磨合规则接管、前端控件禁用） |
| `agent_tuning_log` | 磨合记录：old/new value + reason + source(auto/manual)，趋势图 markLine 数据源 |
| `xiaoji_messages.kind` | 补列：chat / vision / evaluate 触点区分 |
| `subject_plans.source` | 补列：diagnosis / exam_paper / chat 计划来源区分 |

**19 个触点清单**（12 个现成可计数、4 个补埋点、2 个词条触点随词条本走、0 个为计数建新表）：

| 智能体 | 触点 |
|--------|------|
| 对话 chat | 答疑对话（user_actions.chat）、词义讲解（vocab_lookups·chat_ask）、规划/生成/评估分流（use_*_agent）、日志摘要（learning_logs） |
| 规划 plan | 聊天里问规划（use_plan_agent）、诊断生成计划（diagnosis_results）、答卷生成计划（subject_plans.source=exam_paper）、每日学习讲解（learning_content 非空） |
| 生成 generate | 聊天里出题（use_generate_agent）、资源库生成 / 掌握度定向生成（generate_question + touchpoint）、题集创建（create_set） |
| 评估 evaluate | 聊天里问评估（use_evaluate_agent）、做题提交批改（question_records.ai_feedback 非空）、真题交卷分析（exam_paper_records）、画像 AI 总结（profile_card_settings） |
| 小基 xiaoji | 小基聊天 / 识图 / 评价题目题集（xiaoji_messages.kind）、词条抓取（vocab_lookups·xiaoji_vision）、**快捷提问分流**（use_*_agent·touchpoint=xiaoji_quick_ask/xiaoji_gen_card，2026-09-02 补） |

#### 5.14.2 聚合路由

`backend/routers/agent_center.py`，挂载 `/agent-center`，全部需登录 + `verify_user_match`：

| 端点 | 说明 |
|------|------|
| `GET /agent-center/overview?user_id=&days=` | 总览：KPI 六格（总调用/活跃智能体/计划完成率/生成题量/批改题量/词条抓取）+ 协作闭环 5 步（问题入口→计划→练习批改→错题定向→掌握度）+ 小基陪伴线 + **协同增益 5 对**跨表对照（陪伴日 vs 非陪伴日、有讲解 vs 无讲解、首答 vs 批改后重做等）+ 路由转化 + 动态结论文案 |
| `GET /agent-center/agents/{key}` | 单智能体详情：30 天趋势序列 + 4 统计格 + 触点计数表 + 2 个特点面板（每个 agent 不同，如对话 Agent 的意图路由分布、规划 Agent 的三阶段完成率） |
| `GET/PUT /agent-center/agents/{key}/prefs` | 参数读写（agent_prefs） |
| `GET/POST /agent-center/agents/{key}/tuning` | 磨合记录读写（agent_tuning_log） |
| `POST /agent-center/tuning/run` | 立即执行磨合规则评估（详情页「立即评估」按钮） |

**性能**：单请求要拉 15 张表 → **单连接 + asyncio.gather 并发拉取**（串行要 10s+），跨表联合全部在 Python 侧完成（PostgREST 只做单表过滤）；任何查询失败优雅降级返回 `[]`，分析接口不因单表故障整体报错。

#### 5.14.3 磨合规则引擎

`backend/agents/tuning.py`，6 条规则与详情页参数卡「磨合规则」文案一一对应：

| 规则 | 触发条件 | 动作 |
|------|---------|------|
| 规划·每日任务量 | 计划完成率 <50% / >85% | 任务量 -2（下限 1）/ +1（上限 10） |
| 规划·阶段节奏 | 完成率 <40% / 近 14 天 >80% | 降一档 / 升一档（舒缓→适中→紧凑） |
| 生成·出题难度 | 题集收录率 <60% / >85% | 难度 -2 / +1 |
| 生成·错题针对性 | 错题本 ≥10 题且未开启 | 开启 |
| 评估·错因颗粒度 | 重做正确率 <70% | 加细到知识点级别 |
| 小基·关心频率 | 连续 3 天没学习 | 主动关心 +1 档 |

保护机制：用户关闭「自动托管」的参数不碰；同一参数自动调整有 7-14 天冷却期；没有学习记录的新用户不打扰；单条规则失败不影响其余。

触发方式：① 详情页「立即评估」按钮（`POST /tuning/run`）；② **后台每日任务**——main.py lifespan 启动 asyncio 循环，每 24h 对近 14 天活跃用户逐个评估（用户间限速 1s），应用关闭时 cancel。

#### 5.14.4 前端页面

- `views/AgentCenter.vue`：KPI 行（范围筛选 7/30/90 天联动）+ 协作闭环 + 协同增益 + 路由转化 + 5 张智能体卡（效果指标 + 触点明细 + 可行动建议）→ 点击进详情
- `views/AgentDetail.vue`：Hero + 4 统计格 + 近 30 天趋势图（ECharts 平滑折线 + 渐变面积 + 十字准线 tooltip + 图表/表格双视图，**磨合记录 markLine 竖虚线标注**形成「调整点 vs 指标变化」证据链）+ 触点明细表 + 可行动建议横幅（「一键应用」直接落库 prefs）+ **参数调节**（分段选择/滑块/开关三类控件，每参数独立「自动托管」开关，开启后控件禁用并显示磨合规则与上次调整记录）+ 磨合时间线 + 重置出厂/保存/立即评估
- `api/agentCenter.js`：七个 API 封装；`utils/mockAgents.js` 保留作为字段级映射注释（已全部替换为真实数据）

#### 5.14.5 小基页队长制：呼叫对象下拉 + 队员真实分流（2026-09-02 全套改造）

**定位（08-27 定方向，09-02 落地）**：小基是队长（常驻陪聊调度），专业队员以自己身份在小基世界干活；「对话 Agent」**并入队长**（小基 = 通用对话能力），智能体中心保留其数据卡片。

**交互（用户拍板）**：输入区**工具行**内「呼叫」下拉框选角色（与上传图片/语音等按键同一行）——**小基 5 种模式**：小基（队长）/ 生成 Agent / 规划 Agent / 评估 Agent / 自定义出题（动作不是身份：选中即弹表单并回退上一选择）。选择 localStorage 记忆；**顶部导航**状态（小基名字下方）由「在线」**改为当前角色身份**（按所选队员配色：队长 · 陪聊 / 生成 Agent · 出题…）；输入框 placeholder 按角色切换。

**真实分流（后端按 agent_key 分道，`routers/community/xiaoji.py`）**：

| 呼叫对象 | 真实行为 |
|---------|---------|
| 小基（队长） | 原陪伴聊天通道（人设/语气/上下文不变） |
| 生成 Agent | `POST /community/xiaoji/agent-generate`：用户说了知识点→指定出题；口头禅/留空→**自动选题**（60 天掌握度薄弱→错题主题→综合）→ 复用 `/questions/generate` 真实生成落库 → 题目卡回聊 + 「🎯 选题依据」；薄弱定向自动降「简单」档 |
| 规划 Agent | chat-stream 带 `agent_key=plan`：规划师人设 + **服务端注入真实数据**（学科计划数 / 30 天任务完成率 / 近 7 天逐日 / 自定义计划进度），回复带「查看我的学习计划」行动条 |
| 评估 Agent | chat-stream 带 `agent_key=evaluate`：裁判人设 + 真实数据（30 天做题量/正确率/近 7 天对错/薄弱 TOP5/已掌握/真题卷数），回复带「查看评估报告」行动条 |
| 自定义出题 | 弹窗卡片：新增**学科锚定下拉**（通用自动判定，堵住「不指定科目默认偏 Python」）；沿用真实生成管线逐道出题卡 |

**署名持久化**：assistant 消息落库 `agent` 字段（`backend/sql/fix_xiaoji_agent_column.sql` 补列，幂等），历史消息/刷新后徽章不丢；库表未执行时降级普通保存不阻塞聊天。智能体中心小基卡新增「快捷提问分流」触点（action_touch 组合计数）。

### 5.15 词条本

位于 `/wordbook`（2026-08-23 新增）。把「查词 → 抓取 → 熟练度 → 复习 → 定向出题」串成闭环：用户在对话里问词义、用小基识图拍题时自动收集生词，词条卡打分累积熟练度，薄弱词可复习、可一键生成练习题。

#### 5.15.1 词条生命周期

```
对话问词义 / 小基识图提词（ChatArea detectVocabCards 三模式提取）
  → 渲染词条卡（GET /vocab/entries/{word}，无则 AI 生成全局缓存）
  → 自动记录触点（POST /vocab/lookups，chat_ask / xiaoji_vision）
  → 「认识/不认识」打分（POST /vocab/mastery，EWMA 平滑）
  → 词条本（GET /vocab/wordbook，统计 + 筛选 + 列表）
  → 复习模式（薄弱词逐卡过关） / 薄弱词定向出题（POST /vocab/practice-set
     → questions + generation_history → 资源库「生成历史」练习）
```

#### 5.15.2 数据设计

`backend/sql/vocab_tables.sql`（可重复执行）：

| 表 | 说明 |
|----|------|
| `vocab_entries` | **词条本体全局共享**：word 唯一，AI 生成一次全员复用（phonetic/meaning/example/tags/source） |
| `vocab_lookups` | 抓取/讲解记录（user + word + touchpoint：chat_ask 对话问词义 / xiaoji_vision 识图提词），兼作智能体中心触点计数源 |
| `word_mastery` | 熟练度（UNIQUE(user_id, word)，EWMA 平滑，与知识点掌握度同构） |

熟练度算法：`新分 = 旧分 × 0.7 + 目标 × 0.3`（认识 → 100，不认识 → 20），初始即目标值；≥80 已掌握、<60 薄弱。

#### 5.15.3 后端 API

`backend/routers/vocab.py`，路径内嵌 `/vocab` 前缀，全部需登录：

| 端点 | 说明 |
|------|------|
| `GET /vocab/entries/{word}` | 查词条；不存在 → call_llm(t=0.4) 生成（system prompt 限定只输出 JSON + 容错正则提取）→ 缓存入库；插入失败也返回内存条目 |
| `POST /vocab/lookups` | 记录触点（去重、小写、单次 ≤20 词） |
| `POST /vocab/mastery` | 认识/不认识打分 → EWMA 更新 + 计数 |
| `GET /vocab/stats?user_id=` | 词条本统计：总数 / 已掌握 / 薄弱 / 平均熟练度 |
| `GET /vocab/wordbook?user_id=&filter=` | 词条本列表（熟练度升序薄弱在前；filter: all/weak/mastered；释义 `in()` 批量补全前 100 条，避免 N+1） |
| `POST /vocab/practice-set` | 薄弱词定向出题：call_llm(t=0.8) 每词一道单选题（含中文解析）→ 写入 questions（source=generated）+ generation_history → 资源库练习 |

#### 5.15.4 前端交互

- `components/ChatArea.vue` 词条提取 `detectVocabCards` 三模式：① 问词义（"abandon 是什么意思"）② 整句就是一个单词 ③ 识图模式从 AI 回复提取英文生词（stopwords 过滤，≤5 个）；回复下方渲染词条卡
- `components/VocabCard.vue`：词 + 音标 + 释义 + 例句 + 「认识 ✓ / 不认识 ✗」打分（实时显示熟练度）；挂载自动记录 lookups；触点可复用（chat_ask / xiaoji_vision / wordbook）
- `views/Wordbook.vue`：4 统计格 → 筛选（全部/薄弱/已掌握）→ 列表（词 + 释义 + 音标 + 熟练度条 + 对/总次数）→ **复习模式**（薄弱词逐卡过关，进度 N/M）→ **薄弱词出题**（生成后跳资源库）
- 入口：侧边栏「词条本」（蓝绿渐变图标），路由 `/wordbook`
- 说明：`xiaoji_vision` 触点当前实际来自**主对话区带图消息**（ChatArea 识图模式提词），小基页（XiaojiCall）尚未接入词条卡；复习模式打分不重复记 lookups

### 5.16 视频库（2026-09-04 新建）

**定位**：轮盘一级模块（NAV_ITEMS「视频库」+ `video-library.png` 图标，`/video-square`）。自营「知识点级」模板生成视频库，取代外部视频推荐。视频与题目解耦——检索键 = 知识点（subject + 短哈希），一个知识点其下所有题复用同一条；覆盖资源库生成题与学科计划题库，天然适配多端（小程序复用同一 API 与公共桶音频）。

#### 5.16.1 生成引擎与分镜脚本

- **链路**：qwen-flash 分镜脚本（DashScope，`settings.QWEN_VIDEO_MODEL`；**2026-10-11 由 qwen-turbo 换过来** —— 旧模型初稿质检 0/5 合格、修补后仍 2/5 出不了片）→ 千问 TTS（小基同款四音色 longan\*，语速 6 档 `VIDEO_TTS_SPEED`，**只用阿里云模型**）→ Supabase Storage 公共桶 `video-lib/{id}/audio.mp3`
- **分镜脚本 v3**：`title / hook / scenes[{mood, widget, params, narration}] / narration`；构件白名单 point·array·balance·example·phrase；口播 ≥240 字质检 + 失败修补重写一次；mood 四态（lecture 严谨 / story 轻松比喻 / highlight 重点强调 / demo 例题示范）逐镜切换，旁白语气随之变化
- **队列**：进程内 asyncio worker（lifespan 挂载，`VIDEO_WORKERS` 默认 1）；`(subject, knowledge_key, angle)` 唯一格 + generating 占位幂等；失败自动重试 1 次，failed 旧格 409 自愈复活（先复活后新插，杜绝重复行）
- **触发**：题目落库 fire-and-forget `ensure_videos`（`questions.py`）；学科计划暖库 CLI `scripts/warm_video_lib.py --per N`（每考纲各取热搜前 N）/ 后台批量生成；`POST /video/lib/ensure|warm`、`GET /video/lib/related`（100 本知识点 / 70 同学科 / 55 全局 + `question_video_links` 快照）
- **省钱原则**：知识点级去重、按格生产（低 1 / 中 3 / 高 6+ 待热度扩产）、脚本与音轨解耦、命中即复用、失败降级 B 站搜索卡

#### 5.16.2 广场·详情·互动

- `/video-square` 广场：学科 chips（17 考纲）+ 搜索 + 最热/最新/点赞榜；卡片 = 脚本首节内容预览 + 播放键 + 角度/时长/作者/播放点赞
- `/video/:id` 详情：点赞/收藏（toggle 幂等 + 冗余计数）、评论（软删除、本人可删）、举报（6 理由 → 后台）、分享链接复制、播放上报（use_count + 人日去重 views_count + **热点词库** video_keyword_hits）
- 我的：生成（学科 + 知识点 + 角度可选，作者 = 本人昵称头像，初始仅自留）、发布审核流（private → pending → public/rejected）、重试、删除；收藏列表
- 生成主（author）：官方基智（logo 头像角标）；用户生成走昵称头像

#### 5.16.3 播放器与视觉语言

- `VideoLessonPlayer`：16:9 舞台 + 电影黑边/暗角/颗粒 + 镜头缓推；背景池 4 套程序化背景（按视频身份稳定抽取）+ 4 mood 氛围色联动（讲知识冷静蓝 → 比喻暖橙 → 重点脉冲红 → 例题紫）
- **分镜演出台**（真·演示动画，画面主体 = 图形在演）：array（**带「左指针/右指针」标签的大指针连续滑行**、数字飞出相加、和值 0→N 滚动、判决「太大/太小」、命中绿爆）/ balance（易错对比 + 双印章）/ example（例题演算台：题干 → 步骤推进 → 答案盖章弹入）/ phrase（金句逐字砸入）+ point 批注（限用）
- 开场 = **钩子屏**（悬念问题，无标题屏）；片尾小结 + 金句；**单行字幕**（10~18 字按标点合并切句、句尾符号不显示、整句上屏）
- 旧 sections 脚本优雅降级（板书/卡片两模板）

#### 5.16.4 数据表与后台

- 表：`video_library`（含 owner_user_id / publish_status / 四计数）、video_likes、video_favorites、video_comments、video_reports、video_views、video_keyword_hits——RLS 全放行 + 三角色授权
- SQL 四件套（幂等）：`create_video_library.sql` + `fix_video_library_author.sql` + `fix_video_social.sql` + `fix_video_storage_policy.sql`
- 后台 `/admin/videos`：概览 7 格（总数/在播/待审核/生成中/失败/总播放/待处理举报）→ 全量视频表（通过/驳回/下架/重试）→ 举报台（驳回 or 下架）→ 批量暖库（考纲 × 每科 N × 角度数）→ 全部写审计日志

### 5.17 自定义快捷键（2026-09-28 新增）

用户要求：「搞一个自定义快捷键，在设置里面搞」+「**应用内生效**」+「**跟随账号**」。

#### 5.17.1 目录结构

```
frontend/src/shortcuts/
  registry.js           动作清单（唯一数据源 · 25 个动作）
  combo.js              组合键规范化 / 解析 / 匹配
  store.js              绑定状态 + 本地缓存 + 账号同步 + 冲突检测
  manager.js            分发器（全站唯一 keydown 点）
  ShortcutsSection.vue  设置页 UI（录制态 + 冲突提示）
backend/sql/user_shortcuts.sql   表（照 user_theme_settings 先例）
backend/routers/auth.py          GET/PUT /auth/shortcuts
```

**新增一个可绑定的动作 = 只在 `registry.js` 加一条**，分发器、设置页列表、冲突检测、恢复默认全部从那里读。

#### 5.17.2 为什么要有「分发器」这一层

键盘事件原来散在三处，**先后取决于监听器注册顺序**：`desktop/index.js` 的浏览器快捷键拦截、`GlobalSearch.vue` 的 Ctrl+K、各组件的 `@keyup.enter`。那是隐式依赖 —— 用户把 Ctrl+R 绑成别的动作时，谁吃掉事件就变得不可预测。

收进一个分发器后，优先级是**写在代码里的常量**：

```
① 内置屏蔽（internal）—— preventDefault 后什么都不做
② 输入态保护 —— 焦点在输入框时放行一切无修饰键的按键（否则打字就被吃）
③ 用户绑定
④ 默认绑定
```

> ⚠️ **① 必须排在 ② 之前。** 屏蔽的那几个键里 **F5 / F12 是裸键**（无修饰键），
> 正好落进 ② 的放行条件；顺序反了，焦点一在输入框里它们就漏网 ——
> 用户打着字按 F5，页面刷新、草稿没了。
>
> 这个 bug 特别容易看着「好像是好的」：同批的 Ctrl+R / Ctrl+P / Ctrl+U / Ctrl+Shift+I
> 都带修饰键，根本不进 ② 的放行分支，**一直是对的**。实测确认过：
> 焦点在页面时 6 个全屏蔽，焦点在输入框时**只有 F5 和 F12 漏**。

已拆掉两处旧监听：`desktop/index.js` 的拦截 → 变成 `sys.block*` 内置动作；
`GlobalSearch.vue` 的 Ctrl+K → 变成 `action.search`，**用户现在能改它了**。

#### 5.17.3 存储：本地缓存 + 账号权威

| 层 | 作用 |
|---|---|
| localStorage | 缓存。首屏立刻能响应按键，不用等账号资料回来；未登录时它是唯一来源 |
| `user_shortcuts` 表 | **权威**。登录后拉取、改动后回写，换电脑也在 |

**合并规则：账号里有的以账号为准，账号里没有的保留本地** ——
「没登录时改过、然后登录」不会把本地改动吞掉。

表结构用 JSONB 存整个映射（`{"nav.home": "Ctrl+Shift+H", ...}`）：
快捷键是**变长映射**，没法像主题那样「一个设置一列」。**空串表示主动解绑**
（与「没有这个键」区分开）。增删动作**不需要动这张表**，注册表里没有的 id 会被忽略。

#### 5.17.4 一个不存在过的动作

第一版按惯例加了 `action.theme`「切换深浅色」。查了才发现：**项目 09-03 就去掉了浅/深开关**，外观改成四轴定制，theme store 里根本没有这个方法。那个动作按了不会有任何反应 —— 已删，并在 `registry.js` 里留了说明。

> 这正是这个项目最忌讳的「看起来有、其实是空的」。

### 5.18 异步任务队列（Redis + arq，2026-09-28 新增）

用户：「**最好先架构好这个消息队列，不然后期麻烦一大堆**」。

#### 5.18.1 为什么需要

`video_gen.py` 原本已有**进程内队列**（`asyncio.Queue` + `_pending` 去重 + worker 循环），设计底子是对的（队列只传标识、状态落在数据库行里）。但有四个洞：

1. **只在进程内** → 重启全丢
2. **多 worker 不协调** → 起两个 uvicorn = 两套队列，同一格重复跑
3. **没有统一重试/退避** → 每个模块自己实现一遍
4. **前端只能轮询，且会提前放弃** → 视频生成实测 **4 分 14 秒**，小程序轮询 5×8s=40s 就放弃 —— 这正是「视频一直加载不出来」的根因之一

而且 `asyncio.create_task` 已经在四处各写各的。

#### 5.18.2 一个重要取舍：不是所有 create_task 都该迁

| 类型 | 例子 | 处理 |
|---|---|---|
| **用户等着的长任务** | 视频生成、交卷后批量 AI 分析 | **进队列** |
| **藏延迟的优化** | 记忆压缩、智能体 grounding 预取 | **留在原地** |

第二类本来就是「顺手做掉、丢了也无所谓」，挪进队列会从「让响应更快」变成「延迟执行的副作用」，反而错。

#### 5.18.3 落地与约束

```
services/task_queue.py   队列封装 + 任务实现 + 完成通知
worker.py                常驻 worker 入口（带 Redis 预检）
config.py                REDIS_URL + TASK_QUEUE_FALLBACK_INLINE
```

**关键设计：Redis 连不上时默认抛错，不静默降级。** 这个项目在「看起来在跑、其实没跑」上吃的亏太多了。真要退回进程内执行，必须显式打开 `TASK_QUEUE_FALLBACK_INLINE=true`，且日志里会有 ERROR。

**完成通知**：任务跑完写一条进 `notifications` 表（走**唯一写入入口** `notify()`，聚合去重由它统一处理，见 5.8.2），用户去消息中心看。**不推 SSE/WebSocket**。

#### 5.18.4 ⚠️ 考试批量分析**没有迁**，理由是它还不满足前提

`exam_papers._batch_ai_analyze_wrong` 是模块私有函数、入参是**内存里的列表**，且它在 `_save_paper_record` **之前**触发 —— worker 无从按 ID 重读。要迁得先重构：**先存记录、再按 `record_id` 入队**。

> **排队的前提是「任务能被标识符重新捞起来」**。不满足就别硬塞 ——
> 硬塞进来只会做出一个跑不通的任务。

**部署依赖**：服务器要装 Redis 并常驻 `python worker.py`，`REDIS_URL` 要进生产 `.env`。

### 5.19 页面命名册与功能树（2026-10-16 新增）

#### 5.19.1 `utils/pageMeta.js` 是页面清单的唯一数据源

它导出三份：`STATIC_PAGES`（用户页面）、`ADMIN_PAGES`（后台）、`AGENT_PAGES`（五个智能体）。
每条含六个字段：

| 字段 | 用途 |
|---|---|
| `title` / `path` | 展示名与路由 |
| `aliases` / `initials` | 搜索关键词与拼音首字母（**只有全局搜索用**） |
| `group` | 归属分区 —— **功能树的层级从这来** |
| `desc` | 一句简介 —— **功能树悬浮预览用** |
| `wire` | 版式类型（`list` / `table` / `dashboard` / `chat` / `timeline` / `form` / `board` / `call` / `detail` / `tree`）—— **悬浮预览按它画框** |

> ⚠️ **这个文件很容易漏登记，而且漏了不报错。**
> 2026-10-16 对账发现 13 条**用户真的能到**的路由不在里面（`/learning-plan`、
> `/video-square`、`/admin/security` 等）—— 后果是它们**既搜不到、也不在功能树上**，
> 全程没有任何提示。改路由时**顺手登记**是硬要求。
>
> 对账手法（可复跑）：
> ```bash
> node -e "import('./_devtools/webcheck/routes.mjs').then(async m=>{
>   const fs=await import('node:fs')
>   const r=m.collectRoutes('project1/frontend/src/router/index.js')
>   const s=fs.readFileSync('project1/frontend/src/utils/pageMeta.js','utf8')
>   const inMeta=new Set([...s.matchAll(/path:\s*'([^']+)'/g)].map(x=>x[1]))
>   console.log(r.filter(x=>!inMeta.has(x.path)&&!x.path.includes(':')).map(x=>x.path))})"
> ```
> 正常结果应当**只剩** `/` 与 `/login`（落地页与认证流程，刻意不登记）。

#### 5.19.2 功能树 `/xiaoji/tree`

以「小基」为根、按功能分区**径向发散**的可点击树。入口在全局搜索面板的输入栏。

**它不自己维护数据** —— 页面清单来自 `pageMeta`，考纲来自 `navStore.syllabi`
（与全局搜索同一份，且带缓存），只做「按 path 段拼成树」这一件事。

三条设计约定（改之前先读）：

1. **只有叶子能跳转**，分区节点点了是展开／收起 —— 否则点「学习」会直接跳走，根本展不开。
2. **层级按路径段长，不硬编层数** —— `/community/friends` 天然挂在 `/community` 下，
   深浅自然错落。第一版硬编成「分区 → 页面」两层，用户一眼看出「这不是树，是导图」。
3. **到页面为止，不再往下钻** —— 题目、单条帖子、某个视频这类详情页不做节点。

几个踩过的坑（都写在组件注释里）：

| 现象 | 真因 |
|---|---|
| 一进来只看到 9 个分区名 | `initialTreeDepth: 1` —— 这页存在的意义就是一眼看全，默认折叠等于把内容藏起来 |
| 框是歪的 | 径向布局默认把节点**按枝条方向旋转**。圆圈上看不出来，换成方框就全 tilted，要 `symbolRotate: 0` + `label.rotate: 0` |
| 每个分区名连着出现两次 | 分区分组与路径行走各建了一层 |
| 滚轮能把树缩成一个点 | `roam: true` 默认**无限**缩放，要 `scaleLimit` |
| 预览里的版式画了但看不见 | CSS 特异性打架：兜底的 `.tp-wire > b{display:block}`（0,1,1）压过了 `.w-split{display:flex}`（0,1,0）；而 `.w-side` 是 `<i>`，没人设 display，宽度完全不生效 |

> **Flutter 迁移（2026-12-07）**：App 新增 `/xiaoji/search`（防抖 350ms 调
> `GET /community/xiaoji/messages?search=`，本机搜索历史最多 10 条，点结果看全文）
> 与 `/xiaoji/tree`（可折叠分区 + 页面条目，分区只展开/收起、叶子才跳转；
> 页面清单来自 `kFeatures`，考纲从 `/subject-plan/syllabi` 拉取）。
> 两个入口都收在全局搜索弹窗（顶栏搜索 / Ctrl+K）；App 端搜索暂不做按 id
> 定位高亮，功能树也不是径向图 / 无悬浮预览。

#### 5.19.3 前端端到端检查集 `_devtools/webcheck/`

零依赖 —— Node 24 有内置 WebSocket，直接驱动本机 Chrome 走 DevTools Protocol，
不装 Playwright（省 ~300MB 浏览器）。

```bash
node _devtools/webcheck/run.mjs --login        # 本地，含登录两阶段
node _devtools/webcheck/run.mjs --target=prod  # 线上（桌面壳实际加载的那份）
node _devtools/webcheck/run.mjs --only=D --login   # 只跑某一组
```

| 组 | 内容 |
|---|---|
| A 路由可达性 | 67 条 × **未登录/已登录两阶段**。按每条路由自己的 `meta.requiresAuth` 判：公开页被重定向 = 失败；受保护页**没**被重定向 = 守卫失效 |
| B 桌面壳配置 | 三处版本号一致、前端 invoke 的命令 Rust 都注册了、窗口方法都在 capabilities 里授权了、`remote.urls` 覆盖实际地址 |
| C 桌宠窗口 | `pet.html` 能否独立渲染、图片有没有裂 |
| D canvas 页面 | **采样画布像素** —— 图表画在 canvas 上，`innerText` 一个字读不到，只查文本等于空过 |

> ⚠️ **默认只读**（这个仓库栽过「测试把数据写进生产库」，见 code-0009）。
> 登录是写操作，要显式 `--login`，凭据走 `JZ_TEST_ACCOUNT` / `JZ_TEST_PASSWORD`
> 环境变量，**不写进文件**。
>
> ⚠️ 判据写松了会**空过**：第一版只查「有没有文本」，结果 63 条路由全渲染同一个登录
> 跳转页（文本长度都是 42），64/64 全绿但什么都没测到。扫描类用例还要加
> 「扫到的数量 > 0」的自检 —— 空集合恒满足任何 all() 断言。

#### 5.19.4 法律文件页与注册协议门禁（2026-10-17 新增）

- 正文唯一数据源：`frontend/src/utils/legalDocs.js`（改协议只改这一份）
- 公开路由：`/agreement`（用户服务协议）、`/privacy`（隐私政策），均为 `requiresAuth: false`
- 渲染：`views/LegalDoc.vue`（整页，带目录）+ `components/LegalContent.vue`（正文）；登录页用 `components/LegalDialog.vue` 弹窗
- 入口：设置 → 关于、落地页 footer、注册页协议链接
- 注册门禁：`agreed` 默认 `false`；未勾选时 `handleSendCode` / `handleRegister` 直接返回，**不请求** `/auth/send-code`；点「获取验证码」会把勾选框滚到视线内
- 桌面端：Tauri 主窗口加载线上站点，网页版部署后自动同步，桌面壳无需改动
- **2026-12-14 更新**：
  - 法律文件版本升到 **2026-12-14**，补充课堂录音、拍照、课件资料、外部分享、
    扫码登录、离线缓存与 AI 处理说明；App 内嵌 JSON 与网页 `legalDocs.js`
    由同一份数据生成；
  - 注册改为**三项分别勾选**：用户服务协议、隐私政策（含课堂录音/拍照/
    AI/离线说明）、年满 18 周岁或监护人同意；三项默认全不勾；
  - 服务端 `/auth/register` 强制校验 `agreed_service` / `agreed_privacy` /
    `adult_confirmed`，缺一项返回 400；通过后向 `user_actions` 写
    `action_type=legal_consent`（含 `legal_version`、IP、UA），便于审计；
  - App 登录页注册表单改为固定画框内滚动 + 提交按钮常驻，小屏不溢出。
  - **部署状态（2026-12-14 晚，已上线）**：网络恢复后 `vercel --prod --yes`
    发布成功；线上 Login / LegalContent / OpenSource chunk 确认含
    2026-12-14、三项同意字段与新开源文档；随后上传 `routers/auth.py` 并重启
    uvicorn（最终 PID 700455），实测缺同意返回 400、完整字段进入验证码校验，
    生产 API 仍 357 条。APK 140.75MB 与 Windows 同步已带新协议与三项勾选。

### 5.20 首屏性能与接口审计（2026-10-17 新增）

#### 5.20.1 Element Plus 按需加载

- `main.js` **不再**静态 `import` Element Plus；`plugins/element.js` 的 `ensureElementPlus(app)` 只加载一次
- `main.js` 的 `LIGHT_ROUTES` 必须覆盖所有**不使用 `el-*`** 的公开页（当前 `/`、`/agreement`、`/privacy`）
- 新增公开页时先判断是否需要 Element Plus：不需要就加进 `LIGHT_ROUTES`，否则登录/应用页的懒加载白做
- 入口从 1.2MB JS + 466KB CSS 降到 72KB + 94KB（gzip 25KB + 25KB）；Element Plus 变成登录/应用页的独立 chunk
- **2026-10-30 回归与二次修复**：`App.vue` 里残留了一行静态 `import { ElMessage } from 'element-plus'`，
  又把整个 Element Plus 拖回 entry（实测 1,173KB / 372KB gzip）。改为拖拽提示时动态 `import` 后，
  入口回到 **76.4KB / 27.4KB gzip**。规则见 5.21.1：entry 链路上**禁止**任何 `element-plus` 静态导入
- 落地页图片：`logo.png` 512px/141KB、小基两张 43KB；新增图片先压缩再放进 `public/`

#### 5.20.2 Vercel 缓存头

- `frontend/vercel.json` 给 `/assets/*` 设 `max-age=31536000, immutable`；`/images/*`、`/logo.png`、`/favicon.png` 7 天
- 部署仓库如果也有一份 `vercel.json`，**必须同步**；HTML 不设长缓存
- 原图以 `*-full.png` 放在 `public/`，占位图是 `logo.png` / `xiaoji_*.png`；不要把原图换回占位图路径

#### 5.20.3 接口审计规则

- 前端调用必须走 `BACKEND_URL` + 统一 `request`；**禁止相对路径 `/api/...`**（线上会打到 Vercel 静态站，返回 HTML）
- 新增/删除接口后跑一次「前端调用 vs 线上 `openapi.json`」对账；2026-10-17 审出并修复 2 处：
  - `QAPage` 的 `fetch('/api/qa/submit')` → 登录后 `request.post('/qa/submit')`
  - `DoQuestion` 的 `PUT /questions/{id}/mistake-status` → 后端无此路由，删除（评卷接口已写错题状态）
- 未使用的 API 导出已清 14 个；新增导出前先确认有调用方

#### 5.20.4 渐进式图片 ProgressiveImage（2026-10-17 新增）

- `components/ProgressiveImage.vue`：`placeholder` 先显示；进入视口 + 浏览器空闲后才加载 `src`（`fetchPriority='low'`），onload 原地替换
- 通过 `$attrs` 透传 class/alt/loading/@click，原有 CSS 选择器不用改
- 落地页：`logo.png`（256px/43KB）→ **`logo-full.webp`（80KB，2026-10-30 从 1.05MB PNG 转出）**；小基 `xiaoji_*.png`（160px/43KB）→ `*-full.png`（210/217KB）
- 未进入视口的图（轮播其它 slide、footer）不会提前下载原图，滚动到附近才加载
- 新增图片时：小图用普通文件名，原图放 `*-full.webp`，页面用 `ProgressiveImage`；`og:image` 用单独的 `logo-og.png`（1200px，避免分享平台不认 WebP）

### 5.21 性能与实时交互（2026-10-30 新增）

#### 5.21.1 入口 JS 与 Element Plus 二次修复

- `App.vue` 在 entry chunk 里。**entry 链路上任何 `import ... from 'element-plus'` 都会把整个库拉回首屏**，
  让 `LIGHT_ROUTES` 的按需加载失效。当前唯一需要 `ElMessage` 的两处拖拽提示走 `warnLater()`：
  `Promise.all([import('element-plus'), import('element-plus/dist/index.css')])` 按需补组件与样式
- 实测（`npm run build`，2026-10-30）：入口 `index-*.js` **76.4KB / 27.4KB gzip**；
  `index.html` preload 的 JS + CSS 合计约 **108KB gzip**。改动前同一条命令为 1,173KB / 372KB gzip
- 约束：新增 entry 依赖前先看它会不会带进 `element-plus` / `echarts` / `jspdf` / `html2canvas`；
  这几类库只允许出现在路由 chunk 或 `defineAsyncComponent` 里
- 路由懒加载现状：`src/router/index.js` 全部 69 处 `() => import(...)`，无静态 view 导入
- 非核心请求现状：消息角标、快捷键同步、readByRoute 信息本来就走 `requestIdleCallback`；
  首屏不要新增同步接口

#### 5.21.2 骨架屏与乐观 UI

- `components/SkeletonScreen.vue`：`variant = list | cards | question`，`count` 控制条数，
  带 shimmer；`prefers-reduced-motion` 下关闭动画
- 已接入：`CommunityFeed`（list）、`ResourceLib` 掌握度（cards）、`SubjectPractice`（question）、
  `SetDetail`（list）、`DoQuestion`（question）。**新增页面加载态优先用骨架屏，不要再加转圈**
- 点赞/收藏（`CommunityFeed.vue` / `PostDetail.vue`）：点击立刻改 `is_liked` / 计数，
  请求失败回滚；`likeBusy` / `collectBusy` 防止连点重复提交
- 原则：只对「失败可回滚、无副作用」的交互做乐观更新；发消息、生成题目这类写入仍以服务端结果为准

**Flutter 真实加载（2026-12-10）**：

- `core/async_ui.dart`：
  - `JzAsyncView`：`initial` 才出骨架；`refreshing` 保留旧内容只叠细进度；
    `loadingMore` 只在底部出条；`error` 有数据时只出顶部提示，不清空页面；
  - `JzAsyncButton`：busy 禁用 + 转圈，防连点；
  - `JzImage`：有 `expectedTotalBytes` 时显示真实下载百分比，未知时不确定进度；
    加载完淡入；失败点击重发；默认 `BoxFit.contain` 不裁切；
  - `JzLoadingMore`：列表尾部加载条。
- `core/job_watcher.dart`：`JobSnapshot` + `JobWatcher` 统一轮询
  `status / stage / progress`；立即拉、串行、超时、连续失败停止、
  前后台暂停恢复；`progress` 为空时 UI 用不确定进度，**不造百分比**。
- 已接入：上传出题（字节 + job 两段真实进度）、学习资料首载/刷新、
  Agent run 详情、漫画封面/分镜/背景、忘记密码弹窗按钮。
- 原则：加载 UI 的生命周期必须等于真实请求 / 任务的生命周期；
  定时器只允许做视觉粒子（如启动封面纸尘），不能推进进度。

#### 5.21.3 社区私聊 WebSocket

**端点与鉴权**

```
WS /community/ws?token=<JWT>&peer=<friend_id>
```

- 浏览器 WebSocket 不能自定义 Header，token 只能走 query（与 `/xiaoji/asr-ws`、`/xiaoji/call-ws` 同套）
- 服务端先 `_verify_ws_token()`：先试自签 JWT，再走 Supabase `/auth/v1/user`；失败 `close(1008)` 后再 accept 之前就拒绝
- `peer` 是可选频道：带 peer 的连接只收该好友发来的消息；不带 peer 的连接收全部（预留给全局角标）

**连接管理**

- `backend/routers/community/realtime.py` 的 `ChatHub`：`user_id -> {websocket: peer}`，
  `push(user_id, payload, from_user)` 按 peer 过滤，单个慢连接 `wait_for(..., 2s)` 后清理
- **⚠️ 连接表在进程内存里**：当前 Docker 是单 worker，所以够用；将来多 worker / 多实例必须换
  Redis pub/sub 或粘性会话，否则消息会落到没有该连接的进程

**发送与接收**

- 发送仍走 `POST /community/message`（敏感词、落库、通知都在原链路）；落库成功后
  `hub.push(receiver, {"type":"chat.message","message":{...}}, from_user=sender)`
- 前端 `composables/useChatSocket.js`：一个聊天框一条连接；25s 发 `{"type":"ping"}`，
  10s 内没收到 `{"type":"pong"}` 视为假死并关闭；断线后 1s/2s/4s/…/15s 退避重连
- 重连成功回调 `onReconnect` → `loadMessages()` 补拉离线期间的消息；发送方不接收自己的回声
  （本地已乐观上屏），接收方按 `id` 去重后追加
- 聊天框开着时收到消息：`scheduleMarkRead()` 300ms 合并一次
  `PUT /community/messages/{friend_id}/read`；该端点同时批量标记
  `private_messages` 和 `notifications(type=chat.message, source_id=好友)`
- 兼容性：WS 不可用时页面仍能正常打开——首屏 `GET /community/messages/{friend_id}`
  拉历史，只是不再实时

#### 5.21.4 小基流式渲染节流

- `CommunityChat` 小基文字聊天改走 `POST /community/xiaoji/chat-stream`，
  固定带 `force_chat: true`（社区聊天框没有派活卡片，不需要路由指令）
- 每 50ms 合并一次 `assistant.content` 更新，最多 20 次/秒；不逐 chunk 触发 Vue 重绘
- `XiaojiCall.streamXiaojiChat` 同样按 50ms 合并 DOM 更新；`feedSpeakStream(chunk)` 仍在每个 chunk
  立即执行，保证 TTS 断句不被延迟
- 上下文没有放大：仍是最近 10 条原文 + 长期记忆摘要 + 并发拉取（`_build_xiaoji_chat_messages`）

#### 5.21.5 后端查询并发与 N+1

- `community/messages.py` 私聊记录：`or=(and(sender×receiver),and(receiver×sender))` 只查双方，
  不再把「我和所有人」的消息拉回 Python 过滤；已读从逐条 PATCH 改为 1 次批量 PATCH
- `get_profile_card`：8 个串行查询 → 7 个 `asyncio.gather` 并发；questions 表不再查两遍
- `community/friends.py` 好友排行：profiles 与 user_stats 并发
- `community/posts.py` 动态流：点赞、收藏、评论三查并发
- 原则：**先批量再循环、能并发不串行**；但写路径仍保持「先落库、再派生通知/推送」的顺序

#### 5.21.6 静态资源与图片

- `logo-full.png`（1.05MB）→ `logo-full.webp`（80KB）；`logo-og.png` 只给社交分享抓取
- `images/placeholder.png` 415px/215KB → 240px/79KB
- 小基 `*_loop.webp`：8fps、短循环、quality 80；idle 938→432KB、sleeping 946→436KB、
  thinking 626→327KB、speaking 449→225KB、happy 265→187KB
- 表情包：9 个动态 GIF（50–144KB）+ 25 张静态 PNG（约 15KB/张），
  统一由 `_devtools/xiaoji_anim/make_transparent_assets.py` 生成，
  清单输出 `src/xiaoji/stickerManifest.json`
- 消息图片/表情补 `loading="lazy" decoding="async"`；新增长图/头像先压缩再进 `public/`

#### 5.21.7 部署、验证与未做项

**部署前必须做**

1. 后端重新部署，确认 `/community/ws` 在路由表里（WebSocket 不出现在 OpenAPI，需看启动路由或实测）
2. nginx / 网关对 `/community/ws` 透传 `Upgrade` 与 `Connection`（现有 `/xiaoji/asr-ws` 已通，
   照同一处配置；否则握手 400/502）
3. 保持**单 worker**；要扩 worker 先把 `ChatHub` 换成 Redis pub/sub
4. 前端在部署仓库重新构建（`npm ci && npm run build`），不要直接搬本地 `dist`

**已做的验证**

- 前端 `npm run build` 通过；入口 76.4KB / 27.4KB gzip
- 后端 `py_compile` 通过；`/community/ws` 用 FastAPI TestClient 验证：合法 JWT 收到 `pong`，坏 token 关闭 1008
- 未做浏览器端双账号实测（需登录态与线上网络）

**待补指标**

- Lighthouse Performance、LCP、TTFT、私聊延迟需要在部署环境实测；构建体积是唯一可直接复现的数字，
  不要在没有测量记录时写具体毫秒数
- Redis 缓存未加：当前热点读都按用户隔离（动态、消息、资料卡），直接缓存会串号；
  下一步若要加，先设计 key 与失效策略，公开数据（公告/题库概览）优先

### 5.22 页面驻扎小基（2026-10-30 新增）

`components/XiaojiPageHost.vue`：登录后的业务页右下角常驻一个可拖动的小基。
不显示在 `/home`（全屏小基）、`/xiaoji/*`（专属页）、`/admin/*`、登录/引导/协议页。
展开后先给「针对这页」的快捷动作，再给通用动作（总结本页、今日概览、截图解析、全局搜索、
传资料出题、找小基聊聊、先躲起来）。

#### 5.22.1 循环动画

- 主形态是 `public/xiaoji/xiaoji_<state>_loop.webp`（8fps 短循环，alpha 透明）；
  idle 会每 7–14 秒随机切 happy / thinking / sleeping，再回到 idle
- 即使 WebP 因网络/浏览器原因没动，`img` 本身还有 `xj-float` CSS 循环浮动，
  保证任何情况下都不是一张死图
- WebP `onerror` 先做一次 cache-bust 重试（dev server 换文件后常见），
  仍失败才回落静态 PNG；静态 PNG 继续走同一个浮动动画
- 拖动时暂停动画，避免和拖拽手感打架

#### 5.22.2 按页面的专属动作

动作注册在 `pageActions` computed 里，按 `routePath` 匹配。点按钮可以直接执行，
也可以只导航；执行中 `actionBusy` 禁用按钮，结果显示在 `mode='action'` 的气泡里。

| 路由 | 专属动作 | 行为 |
|---|---|---|
| `/career*` | 快完成任务 / 可领取任务 / 看好友排行 | 「快完成」拉 `GET /career/task-progress/{uid}`，列出进度 ≥50% 的任务；「可领取」把 `ready && !done && !locked` 的任务逐个 `POST /career/task/claim`，汇总积分，并派发 `xiaoji-claimed-tasks` 刷新学程页；「看好友排行」跳 `/career/rank`（该页已内嵌 `components/community/Rank.vue`） |
| `/subject-plan/*/practice`、`/do-question` | 今日任务 / 看薄弱点 / 问小基 | 分别跳 `/learning-plan`、`/mastery-board`、`/home` |
| `/resource-lib`、`/set-detail` | 薄弱点出题 / 传资料出题 / 掌握度看板 | 跳 `/generate-from-mastery`、打开上传小窗、跳 `/mastery-board` |
| `/evaluation-*` | 生成新计划 / 评估表 / 薄弱点 | 跳 `/generate-from-mastery`、`/evaluation-table`、`/mastery-board` |
| `/learning-plan`、`/plan-detail`、`/plan-preview`、`/daily-learn` | 今日任务 / 掌握度 / 评估报告 | 跳对应页 |
| `/community*` | 动态广场 / 好友私信 / 消息中心 | 跳对应页 |
| `/mastery-board` | 薄弱点出题 / 回资源库 | 跳对应页 |
| `/video-square`、`/video/*` | 视频广场 / 问小基 | 跳对应页 |
| `/message` | 好友私信 / 回首页 | 跳对应页 |
| `/profile-card`、`/agent-center*` | 看掌握度 / 回首页 | 跳对应页 |

**登攀页的好友排行**：`CareerRank.vue` 在本人段位卡下方嵌入 `Rank.vue`（传 `embedded`
隐藏组件自带的标题/分割线），显示好友与自己的段位、积分和名次；点击好友进资料卡；
空态提供「去加好友」。页面监听 `task-claimed` 静默刷新，领奖后名次立即更新。

#### 5.22.3 扩展方式

- 新页面要加动作：在 `pageActions` 最前面加一条路由正则，返回 1–3 个
  `{ icon, label, run }`；`run` 可以是 `() => go('/path')` 或一个 async 处理函数
- 有副作用的动作（领奖励、标记已读）必须：`actionBusy` 防连点、失败有回滚/提示、
  执行完派发事件让目标页面刷新（参考 `xiaoji-claimed-tasks`）
- 不要把通用动作重复写进页面专属动作；专属动作只放「这一页真的有东西可做」的按钮

### 5.23 任务中心与上传任务托管（2026-10-31 新增，2026-11-02 补任务控制）

**任务中心不是独立页面**：一条 `agent_run` 就是一次任务。智能体中心的「任务」页签、
小基头顶进度环、上传小窗共用 `stores/runStore.js` 与 `GET /agents/runs`；
`upload_jobs` 只保留用户确认状态机，并通过 `run_id` 关联到 run。

#### 5.23.1 状态机

```
uploaded → queued → parsing → awaiting_confirm → confirmed
        → queued → generating → ready / failed / cancelled
queued / confirmed / generating 均可 → paused → queued（继续）
```

- `awaiting_confirm` 是用户确认闸门：解析完只返回可出题点，**不自动出题**
- `confirmed` 由 `/confirm` 写入；`/generate` 用条件更新
  `confirmed → queued`，双击/多标签页只有一个请求能入队
- **`confirmed` 的 run 进度只到 20%（解析完成），不是 100%**；
  生成从 25% 起，否则任务列表会出现「100% 但还在进行」
- 生成中断重跑保护：老任务若 job 已是 `generating` 且 `generated_count > 0`
  且没有 `profile.generate_phase`，不再从头生成，直接失败并提示；
  新任务用 `generate_phase` + `upload_job_units` 判断能否安全续跑
- 落库阶段（`generate_phase=saving`）不再接受暂停；中断后不自动重跑，
  避免重复写 `questions`

#### 5.23.2 队列与并发

- API 只把文件落到 `UPLOAD_TMP_DIR`（默认 `backend/data/upload_tmp`）后返回；
  `upload.parse` / `upload.generate` 进 arq + Redis
- worker：`python worker.py`；`TASK_MAX_JOBS` 默认 4，视频与上传共用
- 跨任务的单题 LLM 总并发 `UPLOAD_LLM_CONCURRENCY`，默认 6；
  单任务内部仍有 `CONCURRENCY=3` 的并发
- 单用户同时进行的任务（queued/parsing/generating）上限
  `UPLOAD_MAX_ACTIVE_PER_USER`，默认 5；超出返回 429
- API 与 worker 必须同机共享临时目录；拆多机时改为对象存储

#### 5.23.3 真实进度与轨迹

- 解析：`extracting`（10–35）→ `profiling`（55）→ `seeding`（75）→
  `awaiting_confirm`（100），并写 `agent_run_steps` 的 `parse` / `plan` 节点
- 生成：每完成一题更新 `5 + 75 × done / total`，复核 82，落库 90，
  完成 100；写 `generate` / `verify` / `aggregate` 节点
- ⚠️ job 的 100 表示「解析完成/生成完成」；run 代表整个任务，解析完成只到
  `progress=20`，生成阶段 25→85，复核 88，落库 92，完成才 100。否则任务列表会
  出现「100% 但还在等你确认」
- `RunBoard` 与 `WorkflowPanel` 读同一份 run：前者看列表/进度，后者看节点轨迹

#### 5.23.4 跨页与取消

- `stores/runStore.js`：有活跃任务时 3s 轮询，空闲 12s；状态从活跃转终态时
  派发 `xiaoji-run-done`，`XiaojiPageHost` 据此弹完成/失败提示
- 头像右上角进度环取所有活跃 run 的平均进度；点开是任务托盘，可取消/去确认/看结果
- 取消入口统一为 `POST /agents/runs/{id}/cancel`：
  进程内 DAG run 走 `cancel_run`；上传任务转发到 `upload_jobs.request_cancel`
- queued/confirmed/awaiting_confirm 直接结束；parsing/generating 置
  `cancel_requested`，worker 在检查点停

#### 5.23.5 任务字段与每用户串行（2026-11-02）

`agent_runs` 新增：

| 字段 | 用途 |
|---|---|
| `kind` | 任务类型（`upload_parse` / `upload_generate` / `question_gen` …），与 `workflow_key` 分开 |
| `queue_pos` | 同用户排队位置；越小越先跑 |
| `pause_requested / paused_at` | 暂停请求与真正停下的时间 |
| `checkpoint` | 预留的通用检查点（当前生成单元在 `upload_job_units`） |
| `heartbeat_at / lease_owner` | worker 心跳与租约归属 |
| `attempt / retry_of` | 重试次数与重试来源 |
| `deleted_at / updated_at` | 软删除与最后更新时间 |

`upload_jobs` 新增 `pause_requested / paused_at / pause_stage / arq_job_id`。
`upload_job_units` 每行是一个「种子 × 题型」生成单元，状态
`pending / generating / done / failed / skipped`，题目生成完立即写回。

**串行守卫**（`services/task_queue.py`）：

1. 执行前取 Redis 锁 `jizhi:task:user:{user_id}`，TTL 7200s；
2. 取到锁后查该用户 `running/queued` 队列头；
3. 如果已有别的 running，或自己不是 queued 队首 → 释放锁，`_defer_by=2s` 重新入队；
4. 暂停/取消/结束的任务直接停止，不重新入队；
5. 进程内 DAG（`_execute_run`）也走同一个守卫。

所以「按顺序执行」是调度层保证的，不是前端拖拽的视觉效果。
拖拽只改 `queue_pos`，通过 `reorder_agent_runs` RPC 原子更新；
只允许排自己的 `queued / paused` 任务，运行中的任务不能拖。

#### 5.23.6 暂停 / 继续

- **可以立即暂停**：`queued` / `confirmed`，不占 worker。
- **可以在检查点暂停**：`running` 的上传出题（`kind=upload_generate`）。
  worker 在题目边界检查 `pause_requested`，等在跑的题完成并落盘后写 `paused`。
- **不能暂停**：解析开始后、单次 LLM 调用、进程内 DAG（当前）。只给取消。
- **继续**：
  - 解析排队态暂停：需要 `input.tmp_path` 的临时文件还在，重新入队 `upload.parse`；
  - 生成暂停：job/run 置 `queued`，重新入队 `upload.generate`；
    按 `upload_job_units` 跳过 `done`，失败单元重试；
  - 进程内 DAG 排队态暂停：重新起 `_execute_run`。
- 暂停时保留临时文件；取消/成功/失败才删。
- 暂停任务不占 worker 槽位，也不阻塞同用户后面的任务（不在队列头里）。

#### 5.23.7 取消 / 删除 / 重试

- **取消**：`POST /agents/runs/{id}/cancel`
  - 已结束任务直接返回终态，不再写 `cancelling`；
  - 进程内 DAG 取消校验 run 归属，不能取消别人的任务；
  - 排队中的 DAG 直接写 `cancelled`，不再返回 409；
  - 上传任务转发 `upload_jobs.request_cancel`，`parsing/generating` 在检查点停。
- **删除**：`DELETE /agents/runs/{id}`
  - 运行中返回 409；排队/暂停/待确认可直接删；
  - 上传任务同步删 `upload_jobs`、临时文件，并软删 `agent_run`；
  - **不删除已生成的题目/题集/生成历史**。
- **重试**：`POST /agents/runs/{id}/retry`
  - DAG 创建新 run（`retry_of` 指向旧 run），保留失败记录；
  - 上传生成只在「还没落库」时允许：`generate_phase` 为
    `generating/verifying` 可从单元检查点续跑；`saving/done` 或已有
    `result_set_id` 返回 409，避免重复题；
  - 还没确认出题的任务不能直接重试，需重新上传。

#### 5.23.8 部署前置

1. 重新执行 `backend/sql/agent_orchestration.sql`：
   补 `agent_runs` / `upload_jobs` 列，创建 `upload_job_units` 表、索引与
   `reorder_agent_runs` RPC。**不执行会导致建 run / 任务列表失败。**
2. 重启 API 与 `python worker.py`；只起 API 不起 worker 会表现为「一直排队」。
3. 先部署后端并重启 worker，再发布前端；否则前端会调用尚不存在的端点。
4. `.env` 不需要新增必填项；`UPLOAD_TMP_DIR` 等都有默认值。
5. 旧任务没有 `kind/queue_pos/profile.generate_phase`：仍能看/取消，
   生成中的旧任务继续走「有产出不自动重跑」的保护；新任务才支持暂停/续跑。

---

### 5.24 记忆流：页面路线记忆（2026-11-04 新增）

> 页面驻扎小基的路线记忆。和「最近访问」不同：它记的是**有方向的走法**，
> 用得越久越准；不是把最近 10 个页面倒序排一遍。

#### 5.24.1 记什么

- 存储：`localStorage.jz_route_memory_v1:{user_id}`，按用户隔离；只在本机，不上传服务器
- 我的路线 `customRoute`：`{ steps: [{ key, path, title }], updatedAt }`；
  用户手动设置（2–10 步），和学习出来的记忆分开存
- 上次锚点 `last`：`{ key, path, fullPath, at }`，用于「接着上次」
- 页面 `pages[key]`：`{ w, n, dwell, last, path, fullPath }`
  - 有效停留 ≥ 5s 才 `n+1`；停留按可见时间累计，切到后台不计
  - `w` 按 **14 天半衰期**衰减，久不用的页面自己淡出
- 方向边 `edges[from][to]`：
  `{ w, n, last, accept, reject, mutedUntil, path, fullPath }`
  - 离开 A 时至少待过 1s，且最后 10 分钟内有交互，才记 A→B
  - 页面 key 用路由模板归一：
    `/subject-plan/abc/practice` → `/subject-plan/:syllabusId/practice`
  - 每页最多保留 6 条出边，全局最多 50 个页面；60 天没碰的自动清理
- 排除：落地页、登录、引导、协议/隐私、管理后台、调试页
- 记录在 `main.js` 全局安装（首屏后异步加载），不依赖页面驻扎小基是否挂载；
  小基在 `/home` 不挂载，但「首页 → 资源库」这条路线必须从首页开始记

#### 5.24.2 推什么

三类建议，**证据不够就不出现**：

| 类型 | 条件 | 文案 |
|---|---|---|
| 接着上次 | 距上次活动 ≥ 30 分钟且 ≤ 14 天；上次不是 `/home`；不是当前页 | 接着上次 |
| 下一步常去 | 当前页出边：走过 ≥ 3 次、占该页出边 ≥ 40%、衰减后有效次数 ≥ 1.2，且比次优高 1.3 倍以上 | 下一步常去 |
| 常走路线 | 下一步再往后一跳也过放松门槛（≥2 次、≥32%、有效 ≥0.9），拼成 3 步 | 你常这样走：A → B → C |

- 反馈：
  - 点击建议 → 强化这条边（`w += 1.5`），并记录 `accept`
  - 点「不太准」→ `w *= 0.35`、`reject+1`、静默 3 天
  - 「接着上次」的「先不用」只清本次会话锚点，下次打开重新判断
- 冷启动：新用户没有证据时整块不渲染，不拿猜测凑数

#### 5.24.3 展示与交互

- 页面驻扎小基气泡顶部新增「记忆流」区（在「针对这页」之前）：
  - 最多 2 个跳转按钮（接着上次 / 下一步常去）
  - 一行常走路线（3 步）
  - 「不太准」（有猜测时）/「先不用」（只有上次锚点时）
  - 「清空记忆」需点两次确认
- 新会话第一次落到业务页时，头像上方出现一次「接着上次 · X」小提示
  （小基靠近窗口顶部时翻到下方）：
  点主体跳转，点 × 本次会话不再提示；不自动跳转、不自动展开气泡
- 每个标签页、每个用户只提示一次（`sessionStorage`）；换标签页/关掉重开才会再判断
- 「清空记忆」只清学习出来的页面/边，用户自己设的「我的路线」保留；
  清空后当前这次访问不再补记，避免刚清空又长回来

#### 5.24.4 性能、隐私与未做

- 记录只写 localStorage，**不发网络请求**；首屏不加载，`routeMemory` 单独成
  9.25KB chunk（gzip 3.57KB），首屏后由 `requestIdleCallback` 安装
- 入口 JS 仍为 77.00KB / 27.59KB gzip（改动前 76.65KB / 27.49KB）
- 只存页面路径、时间、点击，不存页面内容；隐私政策第 6 节已补「常用路线」
- 未做：跨设备同步（如要做，把摘要批量写 `agent_memory`，不要每次导航发请求）、
  页面内动作级路线、基于时段/星期的路线、推荐效果 A/B 指标

#### 5.24.5 自定义路线：我的路线

- 入口：小基气泡「通用」区的「🗺 设置路线」；已设置时，「我的路线」块里也有「编辑」
- 编辑器：
  - 从命名册里选页面（按学习/学程/社区/评估/我的/智能体分组），
    或直接加入「当前页」（保留 query/hash，如题集/学科 id）
  - 2–10 步；支持上移/下移/移除；连续两步不能是同一页
  - 保存 / 取消 / 删除我的路线（删除需点两次）
- 展示：气泡最上方「我的路线」块
  - 当前页在路线中间 → 下一站
  - 当前页是终点 → 回起点（起点就是当前页时不重复推）
  - 当前页不在路线里 → 去起点
  - 路线本身始终显示为 `A → B → C`
- 与学习记忆的关系：
  - `customRoute` 单独存储，不参与衰减、阈值和「不太准」反馈
  - 「清空记忆」只清学习部分，不删「我的路线」；要删路线用编辑器里的「删除我的路线」
- 实现：`routeMemory.js` 的 `getCustomRoute / saveCustomRoute / clearCustomRoute /
  nextCustomStep`；`XiaojiPageHost.vue` 的 `mode='route'` 编辑器
- 验证：离线脚本覆盖保存/读取、按位置取下一步/回起点/去起点、
  清空学习记忆后路线保留、删除路线、2–10 步校验

---

### 5.25 页面事件感知（2026-11-11 新增）

> 页面驻扎小基从「只认路由」变成「知道页面上发生了什么」：答题对错、
> 生成完成、计划排好、网络失败等事件通过轻量事件总线送过来，小基在头像旁
> 做表情或说一句，不打开气泡、不挡点击。

#### 5.25.1 事件总线

- `frontend/src/xiaoji/bus.js`：
  - `emitXiaoji(type, payload)` 发事件；自动补 `page`（当前 pathname）与 `at`
  - `onXiaoji(type, handler)` 订阅并返回取消函数；`type='*'` 收全部事件
  - `XIAOJI_EVENT` 常量：`answer:*` / `generation:*` / `plan:generate:*` /
    `task:*` / `save:success` / `network:error` / `achievement:unlock` /
    `xiaoji:say` / `xiaoji:react`
  - 不依赖 Vue / Element Plus；开发模式下暴露 `window.__xiaojiEmit`
    方便在控制台手动触发
- 页面只发「事实」，不直接操作小基组件；一个订阅者报错不影响页面主流程。

#### 5.25.2 反应规则

- `frontend/src/xiaoji/reactions.js`：事件 → `{ look, duration, cooldown,
  text, bubbleMs, quietOnExam }`
- 主要事件：

| 事件 | 表情 | 文案示例 |
|---|---|---|
| `answer:submit` | thinking | 只做表情，不说话 |
| `answer:correct` | happy | 「稳，这题拿下了。」 |
| `answer:wrong` | thinking | 「没关系，看看错因。」 |
| `generation:start / done / error` | thinking / happy / thinking | 开始搞了 / 出炉了 / 卡了一下 |
| `plan:generate:*` | 同上 | 开始排计划 / 排好了 / 没排成 |
| `network:error` | thinking | 「网络抖了一下，稍后再试。」 |
| `xiaoji:say` / `xiaoji:react` | 直控 | 任何页面可让小基说一句 / 做表情 |

- 同一事件有冷却（答对/答错 1.2s、生成开始 6s、网络错误 8s），
  不同事件之间至少间隔 200ms；答题接口返回很快时 `submit → correct`
  不会被吞掉。
- 考试页（`/exam/`）只做表情、不弹字；正在总结/识图/办动作时小基不抢状态。
- `payload.once` 的事件按「事件类型 + 页面」只反应一次。

#### 5.25.3 展示与交互

- 头像旁的小气泡（`.xj-reaction-chip`），`pointer-events: none`，不挡页面点击。
- 用户打开小基气泡时立刻收起反应文字；拖拽时只做表情、不显示文字。
- 「接着上次」提示也在头像上方时，反应往上叠一层，不互相覆盖。
- 3.2–4.2 秒自动消失；切页/隐藏小基时清空。

#### 5.25.4 已接入页面

- 学科练习 `SubjectPractice.vue`：交卷发 `answer:submit`；编程题或 AI 批改
  拿到明确对错后发 `answer:correct / answer:wrong`；请求异常发 `network:error`。
- 旧做题页 `DoQuestion.vue`：同上（含编程题沙箱判分）。
- 定向生成 `GenerateFromMastery.vue`：`generation:start / done / error`。
- 真题卷 `ExamPaper.vue`：`plan:generate:start / done / error`。
- 考纲详情 `SyllabusDetail.vue`：`plan:generate:*`（含「已存在计划」的重建分支）。

#### 5.25.5 性能与未做

- 总线与反应规则只被 `XiaojiPageHost` 及其页面 chunk 引用，不进首屏 entry；
  构建后入口仍为 77.32KB / 27.71KB gzip，`XiaojiPageHost` chunk
  44.34KB / 16.93KB gzip。
- `prefers-reduced-motion: reduce` 下头像直接用静态 PNG（WebP 不再循环播放），
  反应气泡也不做入场动画；补上 12.4 记录的历史差距。
- 未做：任务完成/失败统一从 `runStore` 发总线事件（当前仍用
  `xiaoji-run-done` 弹完整气泡，避免双提示）；语音/口型；点击反应消息
  打开对应详情；反应命中率埋点。

---

### 5.26 调参圆桌（2026-11-11 新增）

> 四个 Agent 从不同视角会诊一次调参决策，主控 Judge 在硬边界内裁决；
> 每句发言、每条否决、每次参数变更都来自真实 run 与数据库，不是前端动画。

#### 5.26.1 工作流

`tuning_debate`（`backend/agents/runtime/workflows.py`）：

- `evidence`：聚合 16 张表的证据包（行为、错题、掌握度、偏好、历史决策）。
- `data` / `plan` / `evaluate` / `xiaoji`：四个角色并行发言，互不依赖。
- `judge`：等四票到齐后裁决；`final_key=judge`，run 的最终产物就是裁决。
- 节点消息写 `agent_messages`：四票发给 `debate_judge`，裁决发给 `conductor`。
- 预算：默认 6 次 LLM / 120 秒；`dry_run=true` 时不调模型、不写参数。

#### 5.26.2 四个角色

| 角色 | 关注 | 约束 |
|---|---|---|
| 数据 Agent | 事实、趋势、异常 | 只陈述，不给建议 |
| 规划 Agent | 任务量、节奏、内容 | 建议具体、可执行 |
| 评估 Agent | 目标、考试、标准 | 可反对「减负过头」 |
| 小基 Agent | 感受、偏好、沟通 | 尊重形式偏好，不降教学标准 |
| 主控 Judge | 权衡与裁决 | 只能在参数空间内、单次 ≤2 项、置信 <0.6 不改 |

#### 5.26.3 硬边界与落库

- 参数空间：`plan.tasks`(1–10)、`plan.pace`、`generate.difficulty`(1–10)、
  `generate.mistake`、`evaluate.grain`、`xiaoji.care`。
- 单次最多 2 项；int 幅度 ≤2；枚举只能逐档；同一参数 7/14 天冷却；
  `auto_managed=false` 的用户锁定参数不碰；本周 `source=auto` 已达 2 次时，
  圆桌只给建议、不自动应用。
- 应用后写 `agent_prefs` + `agent_tuning_log(source=debate)`；
  同时写 `agent_decisions`（`run_id` 指向圆桌 run；没有可应用变更时
  `status=proposed`）。
- 越界、冷却、锁定的提案写入 run 输出的 `skipped`，前端原样展示。

#### 5.26.4 API 与前端

- `POST /agent-center/debate/run?user_id=`：同一用户已有运行中的圆桌则复用。
- 执行复用 `/agents/runs` 的同一个 DAG 执行器；圆桌 run 可在任务列表与
  工作流轨迹里看到。
- 前端 `components/DebateRoom.vue`：入口在 Agent Center「记忆与调参」页签；
  四张 Agent 卡 + 主控裁决卡 + 消息流；打开时 1 秒轮询，终态停止。
- WorkflowPanel 的 dry-run 不是真实入口，只做无成本演示；真实入口是
  DebateRoom 的「开一场圆桌」。

#### 5.26.5 验证与未做

- 离线 DAG 测试：`evidence → 四路并行 → judge` 全通过；5 次 LLM 调用；
  假 LLM 返回固定 JSON 时，裁决、应用、决策写入路径通过。
- dry-run 测试：0 次 LLM、0 次参数写入。
- `npm run build` 通过；OpenAPI 288 条路径（新增
  `/agent-center/debate/run`）。
- 未做：浏览器真机走查；自动触发（当前手动按钮）；7 天复盘/自动回滚；
  圆桌历史列表（当前展示最近一场）。

---

### 5.27 全局小队协作面板（2026-11-12 新增）

> 任何真实编排 run（团队出题、上传出题、调参圆桌）都能在同一个面板里看到
> 节点依赖、实时状态、A2A 消息和节点产物。单 Agent 聊天不硬套团队图。

#### 5.27.1 入口与展示

- 业务页右下角（小基左侧）出现「协作进行中 · N · P%」胶囊；
  有活跃 run 才显示，点击打开面板。
- 任务列表的「协作图」按钮、工作流 dry-run / 真实团队出题后自动打开。
- 面板：标题 + run 状态/进度/调用/成本/耗时；节点图；节点详情；消息流；运行产物。
- 节点点击后显示该节点的输入、输出、开始/结束时间与错误；
  未开始的节点显示「还没开始」。
- `agentPanelState`（`stores/agentPanel.js`）只存 `open/runId`，组件按 run_id 拉数据。

#### 5.27.2 数据与图布局

- 数据：`GET /agents/runs/{id}` 返回 run + steps + messages；
  `GET /agents/workflows` 返回节点定义与 deps；打开时 1 秒轮询，终态停止。
- 图：按 deps 计算最长路径分层；同层节点纵向居中；边用三次贝塞尔。
  节点状态取 `agent_run_steps.status`：待开始/进行中/完成/失败/跳过。
- 已支持：
  - `question_gen`：plan → retrieve → generate → verify →
    verify_semantic（语义复核）→ repair（有失败时）→ verify_retry → persist → aggregate；
  - `question_gen_quick`：generate → verify → persist → aggregate；
  - `file_to_questions`（上传）：parse → plan → generate → verify → aggregate；
  - `tuning_debate`：evidence → 四路并行 → judge；
  - 未知工作流：按步骤出现顺序串成一条线兜底。
- 上传 run 的 `workflow_key` 是 `file_to_questions`，但执行走 arq/上传管线；
  面板用同一份节点定义渲染，步骤名与定义一致。
- 没有 A2A 消息的 run（如上传）在消息区明确显示「本次运行没有 A2A 消息」。

#### 5.27.3 真实团队出题入口

- 工作流页 `question_gen` 新增「真实团队出题」：
  - 输入知识点 → 二次确认 → `POST /agents/runs`（不带 `dry_run`）→ 自动打开协作面板。
  - 默认出 3 道选择题、中等难度；预计 5–8 次模型调用并写入题库。
  - 取消任一步都不发请求。
- `tuning_debate` 仍走「打开真实圆桌」；`file_to_questions` 由上传小窗触发。
- dry-run 仍保留：不调模型、不写题，也会打开面板用于演示图结构。

#### 5.27.4 性能与未做

- `AgentCollabPanel` / `AgentSquadDock` 都是异步组件，关闭时不轮询；
  入口 JS 约 77.8KB / 27.9KB gzip（改动前 77.3KB / 27.7KB），
  `AgentCollabPanel` 单独 chunk 约 11.4KB / 4.8KB gzip。
- 未做：历史 run 筛选/对比；图节点拖拽；移动端真机走查；
  单 Agent 聊天轨迹（不属于编排 run，不展示）。

### 5.28 智能体闭环：知识库、校验修复、调度与复盘（2026-11-12 新增）

> 这一轮把「生成 → 校验 → 修复 → 落库 → 复盘 → 回滚」补成一条可演示的闭环，
> 同时给赛题要求的「知识库定义与集成」「动态调度」补上真实落点。

#### 5.28.1 知识库定义与多源检索

- 新增 `backend/services/knowledge.py`，把平台已有知识显式定义成四个知识源：
  - `question_bank`：个人题库（题目/答案/解析/知识点）；
  - `upload_docs`：上传资料抽出的可出题点与原文引用（`upload_seeds`）；
  - `mastery`：学情掌握度（`user_kp_mastery`）；
  - `memory`：M3/M4 长期记忆（`agent_memory`）。
- 每个来源有 `key / name / description / scope / kind / table / fields /
  retrieval / citation`；`citation` 形如 `question:{id}`、`seed:{id}`、
  `mastery:{kp_id}`、`memory:{id}`，会写进 A2A 消息的 `refs`，可回指证据。
- `knowledge.search(user_id, query, sources?, per_source=4)` 并行检索，
  统一返回 `{source, source_id, title, snippet, score, ref, meta}`；
  单个来源失败只丢该来源，不阻断其它证据。
- 检索 Agent 已改为调用多源检索；`retrieve` 节点的 `source_counts`
  与摘要会显示「从 N 个知识源取到 M 条证据」。
- `GET /agents/knowledge` 返回来源定义 + 当前用户各来源条目数；
  `GET /agents/knowledge/search?q=` 用于演示和调试。
- 说明：当前是关键词检索（PostgREST `ilike`），不是向量库；
  以后接向量库只需替换某个 source 的 retrieve 实现，调用方与 A2A 协议不变。

#### 5.28.2 校验-修复-落库

- 旧链路的问题：`generate_question_core` 一生成就写库，verifier 再打回也
  删不掉坏题。现在拆成两段：
  - `routers.questions.generate_question_core(..., persist=False)` 只生成草稿；
  - 新增 `routers.questions.save_generated_question()` 负责落库 + 视频排产；
  - 单 Agent 出题（`/questions/generate`、队友出题卡）仍默认 `persist=True`。
- `question_gen` 工作流新增四个节点：
  - `verify_semantic`（verifier，`when=has_passed`）：结构/规则之后，
    再调一次独立模型批量复核「答案是否正确、解析是否支持答案、选择题是否
    只有一个正确项」；复核不可用/预算不足时保留结构校验结果并标 `degraded`；
  - `repair`（generator，`when=has_failures`，最多修 2 道、最多一轮）：
    把校验/语义复核的具体原因拼进 prompt 重出，不复用上一版题干；
  - `verify_retry`（verifier，`when=has_repair`）：复检修复题，并与首轮
    已通过/已打回的题干查重；
  - `persist`（tool `bank.persist`）：只把通过校验的题写入题库，写库前
    再查一次同题；写入 `origin=team_run` 与
    `verification={passed, round, checked_by}`。
- 汇总结论如实区分：首轮通过、修复后通过、丢弃；被修复并通过的首轮失败项
  不再重复计入「丢弃」。
- 全部未过质检时，用户会收到已注册消息点 `evaluation.team_run_failed`
  （聚合），不会假装成功。
- dry-run 仍不调模型、不写库、不检索知识源，可在离线环境跑通整条 DAG。

#### 5.28.3 动态调度

- `routers.agents._route_workflow()` 按 mode 把同一个「出题」入口路由到不同 DAG：
  - `mode=quick` → `question_gen_quick`（生成 → 校验 → 落库 → 汇总）；
  - `mode=team` → 完整 `question_gen`（规划/检索/语义复核/修复/汇总）；
  - `mode=auto` → 读 M4 策略台账，用 UCB 形状的分数在 quick/team 中选。
- **策略台账**（`services/orchestration_policy.py`）：
  - 每次 run 后 `record_strategy()` 记 `pass_ratio / repaired / dropped /
    latency / cost`，不只记「有没有跑完」；
  - 分数 = 贝叶斯平均质检通过率 + 探索项 − 0.05×平均成本 − 0.002×平均延迟(s)；
  - 先验 0.70、先验样本 2；冷启动默认 team；题量 >2 或有补充要求强制 team；
  - 选择依据写进 run input 的 `_routing`，`GET /agents/policy` 可查；
  - 前端 Agent Center「智能体」→「编排策略台账」展示两个臂的战绩与上次依据；
  - **读失败不冒充冷启动**：M4 台账读不到时 `GET /agents/policy` 返回
    `degraded=true` 与 `failed_arms`，面板显示「台账暂时读不到」并说明
    分数可能不是最新；`mode=auto` 此时按安全边界选 team，理由如实写
    「策略台账暂时读不到」，不再说成「还没有历史样本」。
  - **token/成本回填（2026-11-13）**：run 执行期间 `utils/llm_usage` 从模型响应
    的 usage 累计 prompt/completion tokens，并按价格表估算成本：
    deepseek-flash 1/4、qwen-flash 0.15/1.5（元/百万，见 WORKFLOW_STANDARD 附录B）；
    未登记价格的模型只记 token 并计入 `unpriced_calls`。run 的 `tokens/cost`
    与策略台账的 `cost_avg` 因此是真实值；成本通过 `cost_sink` 实时回写预算。
- 快速模式预算：5 次 LLM / ¥0.5 / 120 秒；完整模式：8 次 / ¥0.8 / 180 秒。
- DAG 执行器新增每 Agent 信号量与全局 8 路并发上限：
  - `conductor/planner` 2、`retriever/verifier` 4、`generator/evaluator` 3；
  - `agent_run_steps.degraded` 会记录「预算降级/证据为空」等降级节点。
- 生成节点在预算不足时少出题并标记 `degraded`，不再整体硬失败；
  修复节点最多用剩余预算，不会吃掉汇总节点的调用额度。

#### 5.28.4 7 天复盘与自动回滚

- 新增 `backend/services/decision_review.py`：
  - 每 6 小时扫描 `agent_decisions`：`status=applied`、
    `review_at <= now`、`outcome is null`；
  - 按用户批量取一次近 30 天数据，构造当前快照；
  - 与决策时的 `evidence.recent7`（旧决策退回 30 天 `behavior`）比较；
  - 基线/当前口径不一致（旧决策 30 天 vs 当前 7 天）时判 `insufficient`，
    不自动回滚，避免误判；
  - 判定 `worse / better / flat / insufficient`；
  - `worse` 且有可回滚参数 → 自动回滚（恢复 `old_value`、关闭
    `auto_managed`）、写 `agent_tuning_log(source=review)`、发站内信；
  - 结果写入 `agent_decisions.outcome`（基线、当前值、差值、动作、复盘时间）。
- 阈值（近 7 天对比，宁可漏判不误回滚）：
  - 正确率下降 ≥8pp（且当前作答 ≥3 题）；
  - 计划完成率下降 ≥12pp；
  - 学习天数下降 ≥2 天；
  - 决策后完全没有新行为 → `insufficient`，不判断、不回滚。
- 回滚实现抽到 `agents.tuning.revert_decision()`，用户手动回滚与自动复盘
  共用；只回滚当前值仍等于 `new_value` 的参数，不覆盖用户后来手改的值。
- `POST /agent-center/decisions/{id}/review` 可立即复盘（演示/主动复诊）；
  调参日记卡片展示「7 天复盘：变差/变好/持平/样本不足」、指标差值与
  自动回滚标记。

#### 5.28.5 API 与前端

- 新增：
  ```
  GET  /agents/knowledge?user_id=                  # 知识源定义 + 条目数
  GET  /agents/knowledge/search?user_id=&q=&sources=&limit=
  GET  /agents/policy?user_id=                      # 策略台账（quick/team 战绩、
                                                    # degraded / failed_arms）
  POST /agent-center/decisions/{id}/review?user_id= # 立即复盘
  ```
- 前端：
  - Agent Center「智能体」页签新增知识库卡片（4 个来源、条目数、
    跨库检索结果与 ref）；
  - Agent Center「智能体」页签新增编排策略台账（quick/team 战绩、分数、
    上次路由依据）；
  - 调参日记新增复盘结果与「立即复盘」按钮；
  - 工作流页/协作图节点显示中文名：规划/检索/生成/校验/语义复核/修复/复检/落库/汇总。

#### 5.28.6 验证与未做

- 离线 DAG 测试（dry-run，无网络）：
  - `question_gen` 3 道全通过 → `persist` 3；
  - 模拟第 1 题不过 → `repair` 启动、`persist` 2、丢弃 1；
  - 模拟全部不过 → `persist` 0、丢弃 3，汇总结论如实；
  - `question_gen_quick` 3 道全通过；
  - `tuning_debate` 6 节点完成。
- 修复轮离线测试：2 道首轮失败 → 修复 2 道 → 复检 2 道 → 落库 2、丢弃 0。
- 语义复核单测：模型返回 1 通过/1 打回时正确分流；模型不可用时
  保留结构校验结果并标 `degraded`。
- `python -m py_compile` 通过；`import main` 通过。
- `npm run build` 通过；入口 **约 77.8KB / 27.4KB gzip**，
  AgentCenter chunk **约 49.6KB / 17.7KB gzip**。
- **真实 LLM 冒烟（2026-11-13，体验账号）**：
  - `question_gen`：9 节点全部完成、7 次调用、94.8 秒；
    首轮 1 道通过、语义复核打回 2 道 → 修复 2 道 → 复检通过 → 落库 3、丢弃 0；
    题库行 `origin=team_run`、`verification={round,passed,checked_by}` 已核实。
  - `tuning_debate`：6 节点完成、5 次调用、37.8 秒；规划 Agent 一次 JSON
    解析失败按降级发言处理，主控仍完成裁决；难度 1→2 已写
    `agent_prefs` 与 `agent_tuning_log(source=debate)`，`agent_decisions`
    有 `decision_id`。
  - `question_gen_quick`：1 次调用 / 1,334 tokens / ¥0.002324 / 19.9 秒，
    落库 1 道；验证 `tokens/cost` 回填与策略台账成本项（quick 样本由此产生）。
  - 另一轮 `question_gen`（三角函数）：7 次调用 / **16,966 tokens** /
    **¥0.035072** / 98.7 秒；生成 2 道、失败 1 道，语义复核打回 2 道 →
    修复 2 → 复检通过 → 落库 2、丢弃 0；qwen 与 DeepSeek 的成本在同一 run 汇总。
- **运行时 JSON 解析统一**：`agents/runtime/runners._extract_json()` 改走
  `utils.ai_json.extract_object()`，覆盖 markdown 围栏、尾逗号、截断和字符串内括号；
  失败仍返回 `None` 走降级，不向调用方抛错。`tests/test_runtime_json.py` PASS 6/6。
- **未做/未验**：真实 run 下的策略切换曲线；向量检索；
  自动触发圆桌（复盘变差后只回滚，暂不自动再开会）。

#### 5.28.7 业务页落地：生成题目页的团队出题（2026-11-14）

- 入口：`GenerateFromMastery.vue`（掌握度 → 生成题目）新增
  「团队出题 · 3/5 道」，与「生成单题」并存；单题仍走 `/questions/generate`。
- 点击后创建真实 `question_gen` run，input 带
  `create_set=true / set_name / set_description`；页面立刻
  `startRunPolling` + `openAgentPanel`，右下角悬浮胶囊与协作面板显示
  9 节点实时进度（规划/检索/生成/语义复核/修复/复检/落库/汇总）。
- run 收尾由后端 `_execute_run_body()` 调
  `services/question_sets.create_set()`，把 `output.questions` 里已落库的题
  打包成题集，写 `output.set_id` 与 `run.link=/set-detail?id=...`；
  即使页面关闭/刷新，题集也不会丢。
- `POST /questions/set/from-run?user_id=` 保留为手动补建入口。
- 页面完成后自动跳到 `/set-detail?id=`；`SetDetail` 改为并发取题 +
  失败重试，避免单题请求慢把整个题集显示成「还没有题目」。
- 验证：真实团队 run 从页面跑通（9 节点、面板显示进行中、完成后生成题集）；
  服务端 `create_set` 用真实快速 run 验证（tokens/cost、set_id、link 均正确）；
  `tests/test_question_sets.py` PASS 2/2；OpenAPI **293 条路径**。
- 2026-11-15 补：智能体中心「任务 → 工作流」的「真实团队出题 / 快速出题」
  也带同一组 `create_set / set_name / set_description`；完成后悬浮面板显示
  「打开题集 / 去资源库」，`RunBoard` 对 `/set-detail` 链接显示「看题集」。

#### 5.28.8 交卷解析接入团队（2026-11-14）

- 交卷 `POST /subject-plan/exam-papers/{paper_id}/submit`：
  - 先保存 `exam_paper_records`，再按 `record_id` 创建 `exam_analysis` run；
  - 返回 `analysis_run_id` 与 `ai_analyzing`；不再用 `asyncio.create_task`
    在保存前后改内存列表。
- 工作流 `exam_analysis`：
  - `analyze`（exam_analyst）：按 5 题一批调 LLM；预算 6 次 / ¥0.3 / 180 秒；
  - `verify`：只保留复合键 `section_order_index` 命中、reason 非空的分析；
  - `persist`：把 `ai_mistake_analysis / ai_correction / ai_study_tip`
    写回 `exam_paper_records.question_results`；
  - `aggregate`：按大题统计错题分布 + 去重学习建议（不额外花 LLM）。
- 复合键：结果行写 `section_order`，错题写 `analysis_key`；模型把 `1_5`
  写成裸 `5` 时用 alias 映射回复合键，避免不同大题同号互相覆盖。
- 前端：交卷结果弹窗显示「错题解析进行中 / 已完成 / 未完成」并自动打开
  悬浮协作面板；完成后把分析合并进 `result.question_results` 与
  `history.latest_results`，点「查看解析」直接看错因/正解/建议。
- 真实验证：20 道选择题全错 → `exam_analysis` 4 次调用 / 3,376 tokens /
  ¥0.008038；20/20 分析、20 道写回；复习页显示 20 个 AI 错因块。
  `tests/test_exam_analysis.py` PASS 8/8。

#### 5.28.9 AI 出考卷接入团队（2026-11-15）

- 入口：`SyllabusDetail.vue` 真题套卷标题旁「AI 出卷」；点击创建真实
  `exam_gen` run，右下角悬浮胶囊 + 协作面板显示节点进度，完成后刷新
  考纲页套卷列表。
- 工作流 `exam_gen`（ready，预算 4 次 LLM / ¥0.3 / 120 秒）：
  - `plan`（planner）：LLM 提议卷面蓝图；分区/题量/类别不在白名单就回落规则；
  - `retrieve`（retriever）：从本地题库取客观选择题，按难度分层抽样，题源不重复；
  - `compose`（generator）：组卷成 100 分仿真卷（2–4 个分区、8–25 题），
    分区/题分值自动配平；
  - `verify`（verifier）：题干、选项、答案、解析、重复题逐项校验，坏题丢弃并重新配分；
  - `persist`（tool `paper.persist`）：写 `data/exam_papers/{paper_id}.json`，
    `paper_type=simulation`，带 `source_question_id` 可回溯；临时文件 + replace；
  - `aggregate`（conductor）：汇总题量、分区、跳转 `/subject-plan/{sid}/exam/{paper_id}`。
- 卷面口径：只出客观选择题，固定 100 分；明确标注「AI 仿真卷 · 题库题源，非真题」，
  不冒充历年真题。
- 考纲页合并：`routers/subject_plan.py` 的 `_exam_papers_for()` 把磁盘上生成的卷子
  合并进 `exam_papers`，否则卷子已生成、做题页能开，列表却看不到。
- 现有链路复用：`/subject-plan/exam-papers/{paper_id}` 做题/交卷/解析不需要为新卷改代码。
- 存储边界：生成卷写本地 `data/exam_papers/`，容器重建会丢；正式环境需要挂持久卷，
  或后续迁到 Supabase 表。当前按「单机演示 + 世界可读文件」处理。
- 验证：DAG dry-run 生成 18 题 / 3 分区 / 100 分；真实 LLM 蓝图生成 16 题；
  `tests/test_exam_gen_video.py` PASS 40/40；OpenAPI 仍 293 条。

#### 5.28.10 考卷讲解视频接入团队（2026-11-15）

- 入口：`ExamPaper.vue` 交卷结果弹窗「生成考卷讲解视频」；按本次
  `record_id` 创建 `exam_video` run，悬浮协作面板显示进度，完成后跳 `/video/{id}`。
- 工作流 `exam_video`（ready，预算 4 次 LLM / ¥0.5 / 240 秒）：
  - `gather`（tool `paper.context`）：读卷面 JSON + `exam_paper_records`，
    组装分区、得分、错题、重点题证据包；
  - `plan`（planner）：LLM 生成 4–6 节讲评大纲；输出不可用回落规则大纲；
  - `script`（generator）：LLM 写播放器兼容的 `sections` 脚本（口播 ≥400 字）；
    结构/数字/题号不过关时带原因重写一次，仍不过则回落规则脚本并标 `degraded`；
  - `verify`（verifier）：校验小节数、行数、口播长度；分数/百分比必须来自证据，
    `第N题` 必须是卷面真实题号；
  - `synthesize`（tool `video.synthesize`）：千问 TTS → `video-lib` 公共读桶 →
    写/更新 `video_library`（`angle=walkthrough`，
    `knowledge_key=paper:{paper_id}:{record_id}`）；
  - `aggregate`（conductor）：汇总视频 id、时长、跳转链接。
- 播放器复用：脚本用现有 `sections`（板书/卡片流）结构；`ANGLE_LABELS`
  新增 `walkthrough → 试卷讲评`。
- 边界：没有交卷记录时按整卷结构讲评，不编造成绩；同一次交卷重复生成会覆盖
  同一行视频，不产生重复视频；TTS/入库失败会让 run 失败并如实报错。
- 验证：真实 LLM 大纲 + 脚本 6 节 / 744 字，校验通过；真实 TTS 冒烟
  53,371 bytes；两个 DAG 在无 DB 的 fake store 下端到端跑通；
  `tests/test_exam_gen_video.py` PASS 40/40。
  本轮**未**在本地写入生产 `video_library`/Storage（避免测试脏数据），
  上线前需用体验账号跑一次真实合成。

#### 5.28.11 运行事件流、上下文装配与验收（2026-12-02 新增）

- 目标：给 DAG 运行补「执行粒度」的追加式轨迹，供智能体中心做轨迹、验收、
  成本解释，并记录模型思考过程。
- 表：`agent_run_events`（`backend/sql/agent_run_events.sql`）——
  `id BIGSERIAL / run_id / type / node_key / agent_key / payload jsonb / created_at`；
  只追加，不更新；按 `(run_id, id)` 读。
- 代码：`backend/agents/runtime/events.py`：
  - `bind_run(run_id)` 绑定上下文，子任务继承；无绑定 run 时 no-op；
  - `emit_nowait(type, payload)` 入进程内队列，后台 writer 批量写 Supabase；
  - `emit_threadsafe` 给同步线程（LLM 客户端）用；`emit_thinking` 记录思考；
  - 未配置 Supabase / 表未建 / RLS 拒绝 → 自动降级，只记日志，不影响 run；
  - payload 可 JSON 化，超长文本与长列表保守截断。
- 已埋事件（`agents/runtime/dag.py`）：
  - `run/start`：workflow、mode、input_keys；
  - `step/start` / `step/end`：节点、Agent、状态、耗时、degraded、错误、摘要；
  - `run/end`：最终状态、错误、耗时、各节点状态。
- 模型调用事件（`utils/llm_usage.py`）：`add()` 在 run 上下文里额外发
  `model/call`（provider/model/purpose/tokens/cache hit/miss/reasoning tokens/cost）；
  同步线程通过 `call_soon_threadsafe` 回主循环入队，普通业务调用仍是 no-op。
  `stop()` 返回值新增 `cache_hit_tokens / cache_miss_tokens / reasoning_tokens / details`。
- 思考过程（`agents/llm_client.py` / `qwen_client.py`）：
  - 思考模式仍默认关；置 `DEEPSEEK_THINKING=1` 开启 DeepSeek thinking；
  - 非流式读 `message.reasoning_content`，流式读 `delta.reasoning_content`，
    只记录、不作为正文 yield；
  - 发 `model/thinking`：provider/model/purpose/chars/hash/preview（前 500 字）/
    aborted；全文只在 `AGENT_THINKING_FULL=1` 时落库。
- 读取与展示：
  - `store.get_bundle()` 增加 `events`（最近 200 条，表未建时返回空）；
  - SSE `/agents/runs/{id}/events` 新增 `event` 事件；
  - `WorkflowPanel.vue` 增加「思考与执行轨迹」折叠区：思考预览、模型 token/缓存/
    成本、工具状态、上下文预算；默认最多 40 条；
  - 轨迹筛选 chips（全部/思考/模型/工具/上下文/验收/节点）与后端 phase 同口径；
    Flutter 运行详情同样有筛选 chips，筛选后最多展示 60 条；
  - 事件分页：bundle 带最近 200 条 + `events_has_more`；网页与 Flutter
    可「加载更早的事件」（`before_id`），加载完隐藏按钮；
  - 高亮：`failed` / `fail` / `error` 事件用危险色，`cancelled` / `skipped` /
    `partial` / 超预算用警告色；`/trajectory` 的每条 item 带 `severity`；
  - 同源运行对比：终端 run 自动拉取，>1 个时显示表格（时间/状态/验收/
    成本/耗时），点击切换到对应 run；成本/耗时最低的一次标绿；
    相对当前 run 显示成本/耗时差值（含百分比），验收变化标「变」；
    网页与 Flutter 都可切换「按差价」排序；
    网页可导出 CSV，Flutter 可「复制 CSV」到剪贴板；
  - 思考全文：`AGENT_THINKING_FULL=1` 时 `model/thinking` 的
    `payload.reasoning` 有全文；网页显示「全文」按钮、Flutter 点击整行，
    弹窗查看。bundle 本身按 run 所有者鉴权，学生端不会拿到他人的思考；
  - DAG 节点配色：completed 绿、failed/cancelled 红、skipped 灰、
    running 黄；轨迹事件按 severity 红/黄高亮。
- 上下文装配器（`agents/runtime/context.py`）：纯函数，分段、单段 quota、
  全局 token 预算、低优先级可选段先丢、必需段不丢、manifest
  （段名/token/chars/hash/trimmed/required）。P0 四个接入点均已接：
  - planner：长期记忆段（quota 600，无记忆也写 manifest）；
  - generator：任务补充 + 题库同类题证据（task 400 / evidence 500），
    装配结果作为 `extra` 传给 `generate_question_core`；修复轮按单题
    打回原因再装配一次（task 500）；
  - 语义复核：规则（system）+ 题目（task 3500）+ 输出契约（output_contract）；
  - 调参圆桌四角色：角色约束（system）+ 证据（evidence 2200）+
    参数（prefs 500）+ 输出契约。
  每次装配在对应模型调用前发 `context/assembled`；固定提示词仍留在
  `generate_question_core` 等原处，不在两处重复拼。
  - planner 的长期记忆超过 600 token 时先做一次 LLM 摘要
    （`agents/runtime/context_compress.py`，qwen-flash），再进入装配；
    发 `context/compacted`，`reason=llm_summary`，带
    `source_chars/summary_chars/model`；摘要失败或预算不足时回退配额截断；
  - 其余段发生配额截断/预算丢弃时也发 `context/compacted`
    （dropped/trimmed/total_tokens/max_tokens），前端轨迹显示「压缩/摘要」。
- 验收事件与运行结论（`agents/runtime/verification.py`）：
  - DAG 的 verifier / exam_verifier / 规则校验节点成功后发 `verify/result`，
    payload 为 `{verdict, criteria, checks, evidence, verifier_version}`；
    校验异常发 `verdict=error`；口径 pass / partial / fail / unverified / error；
  - run 收尾由 `build_run_verification()` 折叠 `agent_runs.verification`
    （独立 PATCH，旧库缺列不影响 run 状态写回）；无关 run（如调参圆桌）不写；
  - `WorkflowPanel.vue` 新增「验收结论」卡：结论、检查项、verifier 版本；
    Flutter 运行详情同样展示（`AgentRun.verification`）。
- 工具节点事件：DAG 的 `node.tool` 成功/失败/取消时发 `tool/call`，
  并把 `{tool,status,latency_ms,error?}` 写进 `agent_run_steps.tool_calls`
  （此前该列恒为空）。注意：Agent runner 内部直调的工具（如 retriever 里的
  `bank.search`）还不在 `tool_calls` 里，等工具管线接入。
- 事件读取 API（2026-12-02 第二批）：
  - `GET /agents/runs/{id}/events/history?after_id=&before_id=&limit=`
    事件历史双向分页（after 向前、before 加载更早，不能同时传），
    返回 `{events, first_id, last_id, has_more, limit}`；
  - `GET /agents/runs/{id}/events/stream?after_id=` SSE 增量，只查
    `id > after_id` 的新事件并保留断线游标；终态后留 1.2s writer flush 窗口；
  - `GET /agents/runs/{id}/verification` 单独读验收结论；
  - `GET /agents/runs/{id}/comparison` 同源运行对比：沿 `retry_of` 上溯 root，
    BFS 收集原 run/重试/续跑/分叉，返回状态、验收、成本、token、耗时、
    置信度与最终消息；当前 run 标 `is_current`；
  - `GET /agents/runs/{id}/trajectory?phase=&limit=` 轨迹投影：事件 →
    run/step/model/thinking/tool/context/verify/route 时间线，每条带一句
    detail，返回按 phase 的计数；`phase` 非法返回 400；
  - 旧 `GET /agents/runs/{id}/events`（整包轮询）保留一个版本周期。
- 孤儿 run 恢复（`agents/runtime/recovery.py`）：
  - `_execute_run_body` 运行期间每 30s 写 `heartbeat_at`；
  - 应用启动时 + 每 60s 扫描 `status=running` 且心跳超过宽限期（默认 300s）
    或从未心跳且启动超时的 run，CAS 标 `failed` / `stage=interrupted`，
    写 `recovery/marked` 事件；
  - 只扫代码化 DAG（question_gen / quick / tuning_debate / exam_analysis /
    exam_gen / exam_video），不碰上传任务（上传有自己的 job 恢复）；
  - CAS 失败（期间已收尾/取消/删除）不重复处理；扫描异常只记日志。
- 检查点与断点续跑（2026-12-02）：
  - DAG 每完成一个节点写
    `agent_runs.checkpoint={done_nodes, workflow_key, updated_at}`；
    只存节点 key，不复制状态，状态以 `agent_run_steps.output` 为准；
    workflow_key 不匹配（定义已变）时拒绝续跑，避免旧输出不兼容；
  - `POST /agents/runs/{id}/retry?from_checkpoint=true` 只对 failed/cancelled
    的 DAG run；还原 completed 且 output 为 dict 的节点，创建新 run
    （`retry_of` 原 run）并跳过这些节点；
  - 新 run 为断点节点补 `skipped` step 与 `step/end(resumed=true)` 事件；
  - 断点输出缺失时该节点重跑；上传任务不支持断点续跑，直接走原 retry；
  - 网页与 Flutter 运行详情在失败/取消且有断点时显示
    「从断点续跑（跳过 N 步）」，没有断点时显示普通「重试」。
- 分叉重跑（2026-12-02）：
  - `POST /agents/runs/{id}/fork?until_node=`：保留目标节点上游的断点输出，
    创建新 run（`retry_of` 原 run）并重跑目标节点及其下游；
  - 下游节点按 DAG 传递依赖计算（`agents/runtime/checkpoint.py`）；
    未知节点 400、任务未结束 409、无已完成节点 409、上传任务 400；
  - 网页步骤行与 Flutter 步骤行在任务结束后显示「分叉」；
  - 新 run 的 input 带 `_fork_from / _fork_until`，轨迹里能看到
    `resumed` 节点。
- 幂等去重（`agents/runtime/idempotency.py`）：
  - `effect_key = sha1(user_id | 归一化题干 | 归一化题型 | 归一化知识点)[:32]`，
    不含 run_id（否则重试/续跑/分叉换 run 就拦不住）；
  - `run_persist` 落库前查 `questions.verification->>effect_key`；命中计入
    `deduped`，不再重复写入；查询不可用时回退标题查重；
  - 落库的 verification 带 `effect_key / run_id / node_key`；
  - 全部为已存在的 run 验收判 pass（新增 0、复用 N），不伪装成失败；
  - 视频排产按 `knowledge_key` 唯一格复用，通知在 run 收尾只发一次。
- 指标（`store.get_metrics`，2026-12-02 扩充）：
  - `verification_pass_rate / verified_runs`：从 `agent_runs.verification`
    统计 pass / 带 verdict 的 run；
  - `cache_hit_rate / cache_hit_tokens / cache_miss_tokens /
    reasoning_tokens / model_calls / model_cost`：从 `model/call` 事件聚合
    （按 `agent_runs.user_id` 嵌入过滤，最近 5000 条）；
  - `degraded_rate / degraded_steps / steps_total / failed_steps /
    skipped_steps`：从 `agent_run_steps` 聚合（同过滤，最近 5000 条）；
  - 旧库缺 `verification` 列时自动退回不查该列；事件/步骤表不可用时
    指标为 None/0，不影响主指标；
  - `WorkflowPanel` 新增验收通过率 / 缓存命中 / 模型调用 / 思考 token /
    降级率 / 节点数 chips；Flutter 智能体中心同步展示同一组指标
    （`GET /agents/metrics`），支持下拉刷新（silent reload，不闪整页）。
- 冒烟脚本（需要真实服务/额度，手动运行）：
  - `scripts/smoke_agent_metrics.py`：校验指标字段是否齐全（新/旧库）；
  - `scripts/smoke_xiaoji_reasoning.py`：真实模型跑一次「查看思路」，
    打印摘要与质量提示（长度/围栏/原始 CoT 痕迹）。
- 未做：generator/verify/debate 的段级 LLM 摘要（当前配额足够，只裁剪）；
  讲评视频真实生成需视频 worker/额度；真实模型「查看思路」质量需人工验收。
- 运维：API 只需 `SELECT/INSERT`；`service_role` 额外 `DELETE`
  （保留期清理/测试清理）。旧版 SQL 只授了 SELECT/INSERT，
  需要清理时补 `GRANT DELETE ON public.agent_run_events TO service_role;`。
  2026-12-02 冒烟：表可读、事件写入成功、bundle 能带出 events；
  测试事件 `test/ping` 已清理。
- 验证：`tests/test_run_events.py` PASS 28/28（未绑定 no-op、顺序、子任务继承、
  截断、sink 异常不抛出、跨线程 model/call、reasoning tokens）；
  `tests/test_context_assembler.py` PASS 18/18（估算、顺序、quota、预算丢弃、
  必需段、空输入）；`tests/test_verify_events.py` PASS 32/32（验收口径、
  run 级结论、幂等 deduped、generator 上下文、事件序列化）；
  `tests/test_idempotency.py` PASS 14/14（归一化、键稳定性、落库去重）；
  `tests/test_context_compress.py` PASS 10/10（触发/提示词/摘要清理）；
  `tests/test_trajectory.py` PASS 35/35（phase 映射、时间线顺序、detail、
  summary、筛选、severity、压缩事件）；`tests/test_recovery.py` PASS 18/18
  （DAG 范围、宽限期、CAS、恢复事件）；
  `tests/test_checkpoint.py` PASS 19/19（断点跳过、step/事件、checkpoint、
  输出还原规则、workflow 变更保护）；`tests/test_fork.py` PASS 14/14
  （下游计算、分叉保留上游分支、边界）；`tests/test_comparison.py`
  PASS 21/21（摘要字段、截断、家族排序、相对当前 run 差值）；
  `tests/test_metrics.py` PASS 16/16（验收通过率、缓存命中、降级率、脏数据）；
  `tests/test_llm_usage.py` PASS 10/10；
  `tests/test_runtime_json.py` PASS 6/6；
  `tests/test_exam_gen_video.py` PASS 40/40（DAG 回归）；前端 `npm run build`
  通过；Flutter `flutter analyze` 仅 2 条既有 info、`flutter test` 95 项全过。

---

### 5.29 游戏入口与超大地图（2026-11-15 替换 3D 预览）

> **2026-12-09 暂时下掉**：游戏化暂不对外呈现。网页 `/campus` 路由与
> 「去校园」入口、App 首页「更多」/ 轮盘 / 功能树里的校园入口已移除；
> 网页 `/` 落地页改为直接跳 `/login`（已登录由守卫转首页 / 引导）。
> 游戏代码与资产保留，后续要恢复时按本节重建入口。

> 原 `/campus` 是 3D 图书馆预览（2026-11-04，Three.js 程序化低模）。
> 2026-11-15 起改为超大地图：地图取自《龙之城堡》当前的纯地图世界
> （424320×256320 连续地形），用 `world_base_only.png` 作为 1280×720 底图；
> 加载遮罩与页面边缘复用游戏首页的城堡背景 `menu_bg.png`。网页端只做导览与
> 学习入口，不嵌入游戏。

- 路由：`/campus`（公开，`requiresAuth:false`，仍在 `LIGHT_ROUTES`）。
- 资产：`public/images/campus/campus_map_2d.webp`（1280×720，约 299KB）
  与 `campus_home_bg.webp`（1920×1080，约 285KB）。
- 页面：`views/Campus.vue`；传送点 `campus/hotspots.js`；推荐 `campus/recommendation.js`。
- 传送点（4 个）：回书桌 → `/home`；今日任务 → `/learning-plan`；
  薄弱点 → `/mastery-board`；资源库 → `/resource-lib`。
- 响应式：≥760px 显示地图浮动传送点；<760px 改为 2×2 卡片。
- 移除：`campus/scene.js`、`campus/textures.js`（原 3D 场景与程序化材质）；
  不再从 `/campus` 加载 Three.js chunk。Three.js 仍用于个人画像 3D 星系。
- 修正：第一版误用 `world_map_overview.png`（11-10 的 9 房间 legacy 图），
  用户指出那张早已舍弃；已换回当前超大地图并去掉 9 区域标签。
- 验证：`npm run build` 通过；Campus chunk 约 8.7KB；无 pageerror；
  Playwright 1440×900 / 390×844 截图，4 个传送点正常。
- 边界：地图是静态底图，不是实时游戏画面；游戏内联机、12 关、48 天赋未在网页端。

> **2026-11-20 游戏本体更新（`D:\jizhi-game`）**：加入 15 种树、
> 5 片森林区域、沙漠地貌、树根圆形碰撞与前后遮挡；树木在任意缩放级别保持可见。
> `/campus` 网页仍是静态导览，未嵌入游戏；本轮未改平台代码。

### 5.30 资源库「试卷」页签（2026-11-15 新增）

- 入口：`ResourceLib.vue` 新增「📄 试卷」页签；聚合 12 套真题 + 用户生成的
  AI 仿真卷，支持「全部 / AI 仿真卷 / 真题卷」筛选；点卡片进
  `/subject-plan/{syllabusId}/exam/{paperId}?syllabus_id=...&mode=practice`。
- 后端 `GET /subject-plan/exam-papers?kind=&user_id=`：
  - `kind=all/real/simulation`；
  - 生成卷按 `created_by` 过滤；传 `user_id` 时必须与 token 一致；
  - 不传 `user_id` 只返回真题，避免把别人的生成卷暴露出来。
- `_scan_papers()` 补 `generated_at / created_by`；
  `services/exam_generate.persist_node()` 写 `created_by`。
- 前端 `ExamPapersPanel.vue`；后端未更新到新接口时自动回退为
  「逐个考纲聚合」——现有 `_exam_papers_for()` 已把生成卷并入考纲套卷列表。
- 验证：真实 `exam_gen`（体验账号，cet4）生成 16 题仿真卷，`created_by` 正确；
  `/exam-papers?kind=simulation` 返回该卷，其他 user_id 403；
  试卷页签 Playwright 渲染 12 套真题、无 pageerror；测试生成卷已删除。
- 边界：旧生成卷没有 `created_by`，按无主处理；后端更新前 fallback 会显示
  所有已并入考纲的生成卷。
- Flutter 迁移（2026-12-02）：资源库「试卷」Tab 点卡片进入 App 套卷作答页
  （练习模式）——分区、计时、选择题 / 选词填空 / 匹配题 / 主观题、
  交卷、成绩与逐题解析；答案解析由交卷接口返回。
  结果页内嵌错题分析进度卡（轮询 `analysis_run_id`，可进完整轨迹）与
  讲评视频生成/查看入口（创建 `exam_video` run，按 `video_id` 进视频详情）。
  解析模式已接：资源库卡片「解析」/结果页「查看解析」进入，读取
  `user_history` 并预填上次答案，显示历史正确率、上次答案、正确答案、
  解析与 AI 批改；结果页分析 run 完成后把 `output.analyses` 的
  错因/正确思路/建议回填到对应题；解析模式读
  `user_history.latest_results` 的 AI 错因字段。
  选词填空改为原文行内下拉（按空格切词 + Wrap 自然换行），
  与网页端的行内填空视觉接近但交互是下拉而不是拖拽。
  加载态（加载套卷中…）、顶部横向分区导航（完成勾/滚动高亮）与
  网页版对齐；加载失败提供返回/重试。
  结果页新增「生成备考计划」（2026-12-03）：调用
  `POST /subject-plan/exam-papers/{paper_id}/generate-plan`
  （`period_days=30 / daily_minutes=60`），成功后进入计划详情；
  已有活跃计划时后端返回 `already_exists`，App 直接打开原计划。

---

### 5.31 漫画库（知识漫画，2026-11-23 新增，2026-11-24 加厚）

- 部署状态（2026-12-10）：后端已部署生产（16 条 `/comic` 路由，
  `comic_gen` / `comic_series` 两个 worker 随主进程启动）；
  `comic_series` / `comic_chapters` / `comic_sections` 三表已执行。
  首批 CET-4 样书《四级冒险图鉴》已生成（7 章 25 节，进度 2/25）。
  服务器 ARK key 已于当日替换为可生图的 key（备份 `.env.bak-20261210-comic`）。
- 入口：侧边栏「漫画库」、边缘半椭圆轮盘「漫画库」→ `/comic-square`；
  阅读器 `/comic/:id`。
  前端 `ComicSquare.vue` / `ComicReader.vue`，API 封装 `api/comic.js`。
- 定位：与视频库同构的**知识点级生成漫画**——`知识点 × 画风 × 排版 × 角度`，
  同一格只生成一次，全题复用；输入是知识点，输出是 6–10 页竖屏条漫。
- 形态：每页 1–5 格；每格是**无字画面** + 气泡/旁白/音效层；末尾知识卡 + 自测。
  文字不进图：气泡由前端 SVG/HTML 渲染，改台词不重画、点气泡可朗读。
- 自动节奏（2026-11-24）：新增排版 `auto`，书 `layout="auto"`，
  逐页计划写入 `pages[].layout`，8 页默认
  `L2 → L1 → L3 → L6 → L4 → L1 → L3 → L4`（28 格），10 页 35 格；
  不再整本套同一个模板。前端排版下拉默认「自动节奏（每页 2–5 格）」。
- 内容密度（2026-11-24）：脚本 prompt 要求每页气泡约为格数的 1.5–2 倍
  （3 格 5–6 条、4 格 6–8 条、5 格 8–9 条），每格最多 3 条、每页最多 1 个纯画面格；
  scene 写 40–70 字（环境 + 动作 + 道具）；全书至少 5 种景别；
  知识卡 4 条要点 + 3 道单选。8 页样书从 24 格 / 23 气泡提升到
  **28 格 / 58 气泡**（mock 验证）。
- 页面节拍（2026-11-24）：`pages[].beat` 取
  `hook/setup/attempt/explain/detail/example/pitfall/transfer/mnemonic/recap`；
  自动节奏第一页 `hook`、最后一页 `recap`、不连续重复同一节拍。
- 视觉母题（2026-11-24）：`script.motif` 为全书贯穿道具/意象，
  每格 prompt 重复，要求至少 3 页出现且不含文字。
- 阅读页层次（2026-11-24）：封面头图 + 标题压暗渐变；每页页眉显示节拍与
  「第 x / N 页」；分镜按滚动入场上浮、气泡错峰弹入（`prefers-reduced-motion`
  自动关闭）；知识卡显示「已答 x / N、答对 n 题」成绩条与预计阅读时长；
  导出 PDF 时强制显示所有分镜/气泡，避免截在半透明动画状态。
- 固定角色（跨书一致）：小基 / 小知 / 知老师 / 旁白；`CAST` 把
  **外观（脸/发/眼镜）与固定着装**分开，每格 prompt 重复「固定着装」并加
  「全书不得换装/增减外套/围巾」一致性锁；负面词锁 different outfit 等；
  脚本 prompt 禁止写换装，`_clean_scene` 剥掉「换上/脱下/摘下」等动作。
  2026-11-23 四格测试：小基蓝连帽衫 + 深蓝书包、小知白外套 + 粉围巾、
  知老师棕色长风衣跨格不变。
- 生成流水线：
  `ensure` 命中/占位排队 → LLM 分镜 JSON → 校验/一次修补 → 逐格生图 →
  Pillow 亮度方差选气泡干净区 → 图片转 WebP 上传 `comic-lib` → `ready`。
- 图像 provider：ARK Seedream 5.0 flash（默认）/ DashScope Qwen-Image（备用）/
  mock（本地零成本）。2026-11-23 实测本账号 ARK 4.0/4.5 无权限、5.0 flash 可用；
  Seedream 5.0 要求单图面积 ≥ 921,600 像素，尺寸已上调。
- 文字质检：生图后 `qwen3.8-flash` 判断是否有可读文字；命中则加强
  「黑板/书本/屏幕必须空白」的 prompt 重绘一次（`COMIC_TEXT_QA=1` 可关）。
- 多角色声音：`warm_female`（小基）/ `clear_female`（小知）/
  `bright_male`（知老师）/ `narrator`（旁白）；`POST /comic/tts` 按 `voice_key`
  合成并缓存 `comic-lib/tts/{hash}.mp3`；前端点气泡播放，失败回退浏览器 TTS。
- PDF 导出：阅读器顶部「导出 PDF」+ 文末按钮；前端按需加载
  `html2canvas` + `jsPDF`，逐段抓取 `.cr-intro` / `.cr-page` / `.cr-card`，
  一段一张 A4（黑底、等比居中、漫画页码从 1 开始）；Supabase 公共桶 CORS `*`，
  `useCORS` 可直接抓图；`withNormalizedColors` 处理 `color-mix()`；
  桌面版走 `saveDataUrlNative` 原生另存为，网页版 `pdf.save` 下载。
  实测真实阅读器导出 **10 页 A4 / 2.86MB**；分镜图 lazy 需强制 eager、
  知识卡操作按钮需临时隐藏；按钮显示 `导出中… n/10`。
- 数据：`comic_books`（`backend/sql/comic_tables.sql`）——`pages` 存
  归一化面板/气泡坐标，`script` 存 LLM 原始分镜；唯一格
  `(subject, knowledge_key, style, layout, angle)`。
- 队列：进程内 `asyncio.Queue`，`COMIC_WORKERS=1` 串行；失败重试 1 次，
  仍失败 `failed + error`，前端可手动重试；DB 读/写各 3 次重试，图片上传
  `upsert=True` + 2 次重试，worker 未捕获异常最多重排 3 次（2026-11-23 网络抖动加固）。
- 建表：`backend/sql/comic_tables.sql` 已于 2026-11-23 执行；
  `comic-lib` 公共桶由本机 Storage API 建好。
- 验证：真实 qwen-flash 脚本 6 页 / 18 格通过校验；真实 Seedream 完成
  **8 页整本**（「小基的日常困惑」`4091ca58…`，24 格 / 23 气泡 / 3 点 + 2 题）；
  24 张终图逐张跑 qwen3.8-flash 视觉质检，**0 张有可读文字**；
  24 张全部在 `comic-lib` 存储（0 data URI、0 下载错误）；
  `library/books/status` 均 200；桌面 900px 与手机 390px 预览通过；
  TTS 三条声线上传成功；四格着装测试三人服装跨格不变；
  PDF 导出 harness 抓远程 Supabase 图 + 中文气泡成功（canvas 1328×938、
  PDF 415KB、0 异常 / 0 CORS 失败）；前端 `npm run build`、后端 `py_compile`、
  `tests/test_comic.py` 42 项全过。
- 2026-11-24 加厚验证：`tests/test_comic.py` **68 项全过**（自动节奏计划、
  逐页版式/节拍、气泡密度、景别多样性、视觉母题、prompt 分支）；
  `py_compile` 与 `npm run build` 通过；mock 8 页样书 **28 格 / 58 气泡**，
  桌面 900px 与手机 390px 长图预览通过。
- 2026-11-24 真实 10 页：`87cca53c…`《小基的日常谜题》，
  **10 页 / 35 格 / 40 气泡 / 4 点 + 3 题**，jp_school / auto / story；
  版式 L2/L1/L3/L6/L4 混排，节拍 hook→…→recap；视觉母题沙漏；
  35 张图管线内文字质检 0 次命中；真实 Vue 阅读器 0 异常 / 0 console error，
  `overflowX=0`，导出 PDF 流程走完；实测约 15 分钟。
  密度 40 气泡 = 旧 23 的 1.74 倍，低于 mock 58；如需更厚可提高质检下限。
- 未做：角色参考图/LoRA、视觉模型气泡复核、服务端 PDF/长图、页漫、分享卡、
  点赞/收藏、管理后台、资源库/视频详情入口、通知；更密对白的二次调参。

### 5.32 考纲漫画书（2026-11-24 新增）

- 定位：把漫画从「一个知识点一篇」升级为「一个考纲一本书」。
  书 → 章（考纲维度）→ 节（题库 `sub_category`，最小生成/阅读单位）；
  序章 = `chapter_no=0` 的章，含 1 节。
- 知识点 → 旁白：节脚本 prompt 硬性要求每页至少 1 条
  `speaker=narrator, type=caption` 旁白讲知识；角色对白只服务故事/情绪/冲突。
  质检追加「缺 narrator 旁白」；序章允许空知识卡。
- 生成节奏：建书 = 目录 + 封面 + 排队序章（4 页 / 12 格）；章节点开再生成，
  每节 5 页 / 15 格；章的第一节生成时补一张章级底图，本章共用。
  一本 CET-4 约 6 章 / 24 节，禁止一次全生成。
- 底图：每章一张 16:9（无人物/无文字），Pillow 高斯模糊 26 + 压暗，
  存 `comic-lib/{chapter_id}/backdrop_blur.webp`；阅读器用固定模糊背景层；
  PDF 每页先铺同一张底图再压 72% 暗色，节内容用透明 PNG 叠加。
- 数据：`backend/sql/comic_series_tables.sql` → `comic_series` /
  `comic_chapters` / `comic_sections`；旧 `comic_books` 保留为单篇兼容。
- API：`POST /comic/series/ensure`、`GET /comic/series`、
  `GET /comic/series/{id}`、`POST /comic/series/{id}/view`；
  `GET /comic/sections/{id}`、`POST /comic/sections/{id}/ensure|retry|view`。
- 前端：`/comic-square` 考纲书架 → `/comic/book/:id` 书目（序章 + 章节目录）→
  `/comic/section/:id` 节阅读器；旧 `/comic/:id` 仍可用。
- 验证：`tests/test_comic_series.py` 27 项全过；`py_compile`、
  `npm run build` 通过；**表尚未在 Supabase 执行，真实样书待生成**。
- 待办：执行 SQL（用户计划 2026-11-25）；生成 CET-4 序章 + 第1章第1节样书；
  验收底图/旁白/PDF；再补技术报告/白皮书/PPT。

### 5.33 随堂记录（2026-12-07 首版）

- 定位：面向线上课 / 讲座的「录屏 + 收音 → 按页笔记」。第一版先做
  Web 端完整闭环，作为新比赛（AI 赋能学习生产力 · 移动终端）的验证原型；
  App 原生录屏后续接。
- **模式**：对齐腾讯会议的「听为主、看为辅、双模式输出」——
  - 输入层：语音转写是主材料；共享屏幕只做 OCR 辅助（标题 / 专名 / 公式），
    不分析人物、动作或场景；
  - 处理层：LLM 做摘要、章节划分、待办提取、知识点抽取；
  - 输出层：**课中实时纪要**（约每 2 分钟刷一次）+ **会后完整纪要**
    （总结 / 章节 / 待办 / 逐页笔记 / 知识点）。
- 前端 `/classroom`（`views/Classroom.vue`）：
  - `getDisplayMedia({video, audio:true})` 录屏；`getUserMedia` 收音；
  - 浏览器 `SpeechRecognition`（zh-CN，continuous）做实时转写，按 final
    结果生成 `{start_ms, end_ms, text}` 段；不支持时只生成幻灯片笔记；
  - 录制中每 120s 自动调 `/classroom/live-summary`，也可手动「刷新纪要」；
    结果展示摘要 / 3-6 条重点 / 关键词，失败不打断录制；
  - 每 3s 抽一帧，9×8 灰度差分哈希去重（Hamming < 10 视为同页），
    JPEG 0.72、最长边 1280；超过 40 页按开头 + 均匀抽样保留；
  - 录屏文件只存在浏览器 Blob URL，结果页可播放；笔记 / 章节时间锚点
    可 `seek` 到对应录屏位置；
  - **本课资料**：可添加 PPT/PDF/Word/Excel/文本/图片（≤20MB，最多 5 份），
    走 `/classroom/material` 解析成文本；也可导入视频抽帧（每段最多 20 帧，
    只理解画面、不含声音）；支持「直接分析资料，不录屏」。
  - 结果页「用这节课继续学」：
    - **生成知识点题目**：按知识点调现有出题链路，落库并打包成题集，
      可直接打开 `/set-detail?id=…`；
    - **生成漫画**：按知识点调现有漫画库 `ensure`，返回 book 状态，
      可进 `/comic/:id` 或漫画库看进度。
- 后端（`routers/classroom.py`）：
  - `POST /classroom/material?user_id=`：复用 `services/doc_ingest`，
    返回 `{filename, kind, text, chars, warnings}`；视频由前端抽帧；
  - `POST /classroom/live-summary?user_id=`：取最近 120 段转写，
    输出 `{summary, bullets, keywords}`；失败回落最近 3 段原文；
  - `POST /classroom/analyze?user_id=`：
    输入 `{title, duration_ms, transcript[], slides[], materials[]}`；
    `align_slides()` 按幻灯片 `ts_ms` 切时间窗（第一页前归第一页，无幻灯片
    合成一页）；逐页视觉抽取标题/文字/公式/图示（并发 3，单页失败降级）；
    一次 LLM 输出 `{summary, outline, chapters[], todos[], knowledge_points[],
    slides[]}`；`points.segments` 回填 `start_ms/end_ms` 来源锚点；
    模型失败回退为原文整理（`analysis_status=fallback`）；限制 30 页 /
    800 段转写；
  - `POST /classroom/actions/questions?user_id=`：最多 3 个知识点，
    复用 `generate_question_core` 生成并落库，再用 `question_sets.create_set`
    打包成题集；
  - `POST /classroom/actions/comics?user_id=`：最多 3 个知识点，
    复用 `comic_gen.ensure_comics` 排队生成；
  - 会话持久化（`backend/sql/class_sessions.sql`）：`POST/GET/DELETE
    /classroom/sessions`，只存转写 / 章节 / 待办 / 笔记 / 一张缩略图，
    不存逐页幻灯片图与录屏；表未建时接口明确 503 并指向 SQL；
  - 前端历史页 `/classroom/history`：列出标题 / 时间 / 时长 / 缩略图，
    可打开或删除；`/classroom?session=id` 直接恢复结果。
  - `class_sessions.sql` 已在 Supabase 执行；生产库 insert/get/delete 冒烟
    通过（201/200/200，测试行已清理）。
  - **2026-12-08 移动端 v2**：
    - `backend/sql/class_sessions_v2.sql`：`class_sessions` 增加
      `course_id / course_name / status / version / source / corrections / terms`；
      新增 `class_session_versions` 版本快照表（幂等，需在 Supabase 执行）；
    - 新增 `POST /classroom/sessions/draft`（移动端草稿，v2 列缺失时 503 并指向 SQL）、
      `PATCH /classroom/sessions/{id}`（带 `base_version`，冲突 409，写旧版本快照）、
      `GET /classroom/sessions/{id}/versions`、
      `POST /classroom/sessions/{id}/reanalyze`（用修正后的转写/术语重生成笔记）；
    - `_analyze_core()` 从 `/classroom/analyze` 抽出，`analyze` 与 `reanalyze`
      共用同一条对齐/视觉/LLM 链路；
    - Flutter 新增 `lib/features/classroom/`：列表、采集（连续 ASR、PCM→WAV
      本地落盘、选图/拍照入口）、笔记页（逐页笔记、知识点、转写逐段改错、
      重新生成）；路由 `/classroom`、`/classroom/capture`、
      `/classroom/session/:id`；主导航新增「随堂记录」；
    - `XiaojiAsr` 新增 `silenceSeconds=0` 连续模式与 `onAudioChunk` 回调，
      小基语音的默认行为不变。
    - **2026-12-09 App 本课资料**：采集页与笔记页新增「本课资料」入口，
      支持 PPT / PDF / Word / Excel / 文本 / 图片（单份 ≤20MB、最多 5 份）；
      上传走 `POST /classroom/material` 解析正文，生成 / 重新生成时随
      `materials` 提交；会话落库只存 name / kind / chars 元数据
      （与网页端同口径，正文不长期保存）。采集页保存后通过路由 `extra`
      把资料正文带到笔记页。
    - **2026-12-11 App 学习闭环（P3）**：
      - 笔记页新增「用这节课继续学」：出题练习、再练一次 / 重新出题、
        生成漫画、加入学习计划、掌握度入口；
      - 出题走 `POST /classroom/actions/questions`（≤3 个知识点、每个 2 道，
        后端打包题集），生成后直接打开现有做题页；判分走
        `/questions/evaluate`，掌握度与错题本由后端回写；做题页正常做完
        回传 `{correct,total}`，中途关闭仍为空；
      - 漫画走 `POST /classroom/actions/comics`，结果按知识点显示
        已生成 / 生成中 / 失败；阅读器新增 `ComicReaderPage.book`，
        支持旧版单知识点漫画 `/comic/books/{id}`（轮询、重试、浏览计数
        均切到 `/comic/books/*`），考纲节 `/comic/sections/{id}` 不变；
      - 学习计划复用现有规划预览页，预填本课标题、知识点、3 天、
        每天 10 分钟、难度 10，用户确认后才落库。
- 验证：`tests/test_classroom.py` **PASS 42/42**；新增
  `tests/test_classroom_v2.py` **PASS 25/25**（草稿、409 冲突、快照、版本列表、
  重生成带术语、缺 v2 列 503）；Flutter `flutter analyze` 无新增、
  `flutter test` **179 项全过**（新增随堂记录 3 项）；`npm run build` 通过；
  真实视觉模型对一张幻灯片做过一次理解调用（通过）；未跑真实出题 / 漫画生成。
- 用户已执行 `class_sessions_v2.sql`；经 H3 桥核对 v2 列与
  `class_session_versions` 表存在；生产库冒烟 draft → patch → 409 →
  versions → reanalyze → delete 全通过，测试行已删除、复查 0 行。
- 2026-12-09 真机（iQOO Z11 Turbo / Android 16）验证：课程资料新建、
  小组项目新建与四 Tab、随堂记录连续 ASR 与保存、转写逐段改错、
  本课资料上传（`jz-class-test.txt`，87 字）与按资料生成笔记全部通过；
  Flutter `flutter test` **186 项全过**。
- 2026-12-08 已部署到生产 `/www/wwwroot/backend`：生产 API 由 294 →
  **321 条路径**，含 `/classroom/sessions/draft`、`/materials/courses`、
  `/projects`；`/health` 正常。备份在 `/root/jizhi_backup_20261208/`。
- **2026-12-13 P4 多设备续接（Web + App）**：
  - 会话列表新增 `updated_at / version / source / course_name / status`，
    Web 历史页与 App 列表显示最近修改、来源与版本；
  - Web 结果页新增「转写与纠错」：逐段改错走带 `base_version` 的 PATCH，
    409 时弹窗选择「重新加载最新版 / 另存为副本」；副本由
    `POST /classroom/sessions/{id}/copy` 生成，原记录不动；
  - Web 新增「重新生成笔记」（用修正后的转写走 reanalyze + PATCH）与
    「导出 Markdown」（笔记 + 转写全文，纯前端下载）；
  - App 笔记页 409 同样弹窗选择重新加载 / 另存副本，副本后自动切到新记录；
  - 修复转写编辑弹窗 controller 在退场动画中提前 dispose 的
    used after disposed。
- 2026-12-13 P4 验证：`tests/test_classroom.py` **PASS 52/52**
  （新增列表字段、409、另存副本）；`tests/test_classroom_v2.py`
  **PASS 25/25**；Flutter `flutter test` **227 项全过**（新增版本冲突
  另存副本 1 项），`flutter analyze` 仅 2 条既有 info；`npm run build`
  通过。
- 2026-12-13 双设备真机 + Web 验收通过：
  - iQOO Z11 Turbo 打开 12-09 草稿（v3）；PC 连续改三处到 v6，
    手机刷新看到 v6；
  - PC 改到 v7 后手机仍持 v6 保存 → 409「版本冲突」；
    选「另存副本」→ 新会话（v1、source=app、保留手机改动），
    原记录不变；
  - Web 打开 v7 改转写保存到 v8；PC 改到 v9 后 Web 再改 → 409
    「当前版本 9」；选「另存为副本」→ 新会话（v1、source=web），
    原记录 v9 不变；
  - 导出 Markdown 的标题 / 时长 / 导出时间 / 转写原文正确；
    backlog F12 / W01 完成（34 / 56）。
  - 测试数据：原会话 v9 为测试文案；两条副本保留，用户确认先不清理。
- 2026-12-13 部署：服务器备份 `routers/classroom.py.bak-20261213-p4` 后
  上传，`py_compile` / `import main` 通过；重启 uvicorn 后 `/health` 200，
  生产 API **351 → 352 条**，出现 `/classroom/sessions/{session_id}/copy`；
  公网无 token 访问 copy / 列表均 401。Web 已发布 Vercel，线上 Classroom
  chunk 含「转写与纠错 / 导出 Markdown / 版本冲突 / 另存为副本」；
  APK 140.63MB 已覆盖服务器下载（sha256 `e97be0a5…40304d`），
  `/download/android/latest` 返回 140.63MB。
- **2026-12-14 纠错工作台补完（F10）**：
  - 笔记页支持对「本课摘要 / 知识点 / 逐页笔记」标记有误并填写原因，
    记录写入 `corrections.flags`；有标注时概览下方出现「待修正标注」卡片，
    可一键清除或「按标注重生成」；
  - `reanalyze` 新增可选 `flags`；不传时读取会话 `corrections.flags`。
    `_analyze_core` 把标错范围 / 对象 / 原因写进提示词，要求模型必须修正、
    不得重复；重生成成功后待处理标注移到 `corrections.last_flags`，可追溯；
  - 新增 `GET /classroom/sessions/{id}/versions/{version}`（历史版本内容与
    回看）与 `POST /classroom/sessions/{id}/rollback`（回滚）：回滚先快照
    当前内容，再把旧快照写成新版本（version+1），历史不删除，可再回滚回来；
    冲突同样 409，且只能回滚到更早版本；
  - App 笔记页新增「历史版本」底部面板：版本列表 / 当前标记 / 摘要与
    转写段数预览 / 回滚确认；回滚成功切到新版本并提示。
- 2026-12-14 验证：`tests/test_classroom.py` **PASS 52/52**；
  `tests/test_classroom_v2.py` **PASS 43/43**（新增标错提示词、版本详情、
  回滚、冲突 / 400 / 404）；Flutter `flutter test` **229 项全过**
  （新增标错重生成、历史版本回滚 2 项）；`flutter analyze` 仅 2 条既有 info。
- **2026-12-14 已部署生产**（用户确认「全部一起上线」）：
  - 服务器备份 `classroom.py.bak-20261214-offline`、
    `xiaoji.py.bak-20261214-asrquota`；上传 `routers/classroom.py`、
    `routers/xiaoji.py`；`py_compile` / `import main` 通过；
  - 重启 uvicorn（697316 → 700130，中间因协议校验回滚重启过一次），
    `/health` 200；生产 API **354 → 357 条**，新增
    `/classroom/sessions/{id}/versions/{version}`、`/rollback`、
    `/classroom/asr`；无 token 访问均 401；
  - ASR WS 配额随 `xiaoji.py` 上线。
- **2026-12-14 ASR WebSocket 配额（B06）**：`/xiaoji/asr-ws` 在原有
  query token 验签之后，每次连接消耗一次 `ai_quota`（kind=asr）；
  配额用尽时 accept 后回 `{"error": "今天的 AI 识别次数已用完…"}`
  再关闭；配额查询失败按放行（fail-open，与信誉引擎同口径）。
  新增 `tests/test_asr_ws_auth.py` **4/4**（无 token 拒绝且不扣配额；
  配额用完扣一次并返回提示）。
- **2026-12-14 批量 ASR（B07）**：新增 `POST /classroom/asr`，供弱网 /
  离线补传按分片转写：
  - 入参 `{chunks:[{seq, audio_base64, format}], session_id?}`；
    带 `session_id` 时先校验会话归属；
  - 一次 ≤12 片、单片 ≤6MB、总量 ≤24MB；格式只收 `wav` / `raw`；
  - 并发 2 调讯飞，结果按 `seq` 排序返回；单片失败带 `error`，
    其余分片照常返回；重复 `seq` 只转第一个；
  - 挂 `ai_quota_gate("asr")`，一次批量请求计一次 AI 配额。
  - 验证：`tests/test_classroom_asr.py` **15/15**（乱序排序、重复 seq、
    坏编码 / 识别失败隔离、空片 / 超 12 片 / 格式上限）。
- 待办：Android/iOS 前台服务与后台录音、相机原生拍照、多设备真机双端验收、
  实时纪要流式输出、真实用户测试。

### 5.34 课程资料库（方向二 MVP，2026-12-08）

- 定位：把课件、笔记、题目、漫画按课程收进可检索、可关联、可版本化的空间；
  回答「以前学过什么、相关内容在哪里、哪些积累能用于当前问题」。
- 数据表（`backend/sql/course_materials.sql`，幂等）：
  - `courses`：课程空间（名称 / 学期 / 教师 / 颜色 / 图标 / 状态）；
  - `materials`：资料主表（title / kind / mime / size / hash / summary /
    tags / knowledge_points / content_text / version）；
  - `material_versions`：同名同课程新文件的旧版本快照；
  - `material_links`：资料与课堂会话 / 题目 / 知识点 / 另一份资料的关联；
  - RLS 打开，只给 service_role 读写。
- 后端（`routers/materials.py`）：
  - 课程 CRUD：`POST/GET /materials/courses`、`PATCH/DELETE
    /materials/courses/{id}`；
  - `POST /materials/upload`：复用 `services/doc_ingest`；sha256 去重；
    同名同课程自动建版本并写旧版本快照；LLM 抽标题 / 摘要 / 标签 /
    知识点，失败用文件名 + 正文前 220 字兜底；
  - `GET /materials`：按课程 / 类型 / 关键词过滤；MVP 拉 200 条在 Python
    里过滤，不引入向量库；
  - `GET /materials/{id}`：详情 + 版本 + 关联 + 正文节选；
  - `POST /materials/{id}/links`：建立关联（先校验资料归属）；
  - `GET /materials/{id}/versions`。
- Flutter：`lib/data/materials.dart`、`lib/features/materials/`：
  - 首页：课程筛选、关键词搜索（350ms 防抖）、资料卡、上传、新建课程；
  - 详情：摘要、标签、知识点、版本、关联、正文节选、添加关联；
  - 路由 `/materials`、`/materials/:id`；主导航新增「课程资料」（22 项）。
- 验证：`tests/test_materials.py` **PASS 31/31**（课程 CRUD、上传、
  hash 去重、同名版本、搜索、详情/关联、缺表 503）；
  Flutter `flutter analyze` 无新增、`flutter test` **181 项全过**。
- 用户已执行 `course_materials.sql`；生产库冒烟（建课程 → 上传 →
  同 hash 去重 → 同名版本 → 搜索 → 详情 → 关联 → 删除）全通过，
  测试行已删除、复查 0 行。
- 已随 2026-12-08 生产部署上线（`/materials/courses` 等路由）。
- 待办：版本差异摘要、自动关联建议、语义检索 / RAG 引用回答（后续）。

### 5.35 小组项目空间（方向五 MVP，2026-12-08）

> **2026-12-09 升级方向**：模块更名「项目协作」（导航 / 页面标题）。
> 目标是把任务看板升级为 Agent 项目协作空间：AI 理解大任务 → 拆小任务 →
> 判断 AI / 人工 / 人工审核三类 → 按人数派发 → 审核补提示词 → AI 汇总成果。
> 设计见 `agent_project_collaboration_design.md`；P1 已落地代码。
>
> **P1（2026-12-09）**：
> - SQL：`backend/sql/project_agent.sql`（projects 的 template_key /
>   creation_mode / deliverable / flow_status；project_tasks 的 task_type /
>   ai_action / review_status / review_feedback / depends_on / deliverable /
>   acceptance / output_json / sort_order / plan_version；project_plan_versions）。
> - 后端：`GET /projects/templates/list`（8 个系统模板）、
>   `POST /projects/{id}/ai/plan`、`GET /projects/{id}/flow`、
>   `POST /projects/{id}/flow/transition`、
>   `POST /projects/{id}/tasks/{tid}/review`、
>   `POST /projects/{id}/tasks/{tid}/ai-run`、
>   `POST /projects/{id}/assemble`；缺字段 503 指向 SQL。
> - App：新建项目（选模板 / AI 创作）、AI 拆解预览（任务表 / 意见重排 /
>   确认派发）、项目空间「流程」Tab、任务类型徽章与审核面板。
> - 未执行 SQL 前，旧项目功能可用，AI 拆解/流程/审核会提示先执行 SQL。
> - 2026-12-09 已由用户执行 SQL 并完成生产库冒烟：AI 拆解 10 个任务
>   （review 6 / human 3 / decision 1）→ 派发 → 任务 AI 草稿 →
>   审核通过；测试项目及子表已清理为 0 行。
> - 成果口径：成果页展示「输入资料 / 过程产出 / 最终交付」三类，
>   可预览或跳学习资料；学习资料固定根「项目协作」，项目内容按
>   项目名建子文件夹；项目提交后 status=completed。

- 定位：把课程项目 / 小组研讨 / 实验实践 / 毕设的讨论、资料、待验证问题、
  任务与成果放进一个空间；AI 只提炼建议，不自动指派、不自动改任务。
- 数据表（`backend/sql/projects.sql`，幂等）：
  - `projects`、`project_members`（owner / editor / viewer）；
  - `project_items`（笔记 / 资料 / 课堂 / 题集快照）；
  - `project_comments`（讨论线程）、`project_tasks`（看板）；
  - `project_versions`（成果快照）、`project_activity`（活动流）；
  - RLS 打开，只给 service_role 读写。
- 后端（`routers/projects.py`）：
  - 项目 CRUD、成员添加 / 列表；owner / editor / viewer 三档权限，
    每个写接口逐条校验；viewer 不能评论 / 改任务 / 建版本；
  - 共享条目、评论、任务、成果版本、活动流；
  - `POST /projects/{id}/ai/summarize`：把最近 100 条评论提炼为
    摘要 / 决策 / 待办 / 开放问题；失败回落最近评论，不阻断。
- Flutter：`lib/data/projects.dart`、`lib/features/projects/`：
  - 列表 + 新建项目；
  - 项目空间四 Tab：讨论（发送 + AI 提炼）、任务（勾选完成 / 新建）、
    成果（保存版本）、活动；owner 可添加成员；
  - 路由 `/projects`、`/projects/:id`；主导航新增「小组项目」（23 项）。
- 验证：`tests/test_projects.py` **PASS 32/32**（项目、成员、权限 403、
  讨论、AI 提炼、任务、版本、活动、缺表 503）；
  Flutter `flutter analyze` 无新增、`flutter test` **183 项全过**。
- 用户已执行 `projects.sql`；生产库冒烟（建项目 → 加成员 → 讨论 →
  AI 提炼 → 任务 → 版本 → 活动 → 删除）全通过，测试行已删除、
  七张表复查 0 行。
- 已随 2026-12-08 生产部署上线（`/projects` 等路由）。
- 待办：实时共同编辑、审批流、引用检查（后续）。

### 5.36 Flutter 首页左右展开与全部功能分组（2026-12-08）

- 首页左右各加一个边缘展开键（`HomeEdgeTab`）：
  - 左键：全屏展开网页版半椭圆轮盘（`EdgeNavDock`），上下箭头 / 滚轮旋转；
  - 右键：全屏展开网页版右侧栏（`HomeSidePanel`，问候 / 推荐 / 关心 /
    巡检 / 日志 / 寄语）；
  - 桌面端轮盘与右侧栏已常驻时不再显示对应展开键；展开为不透明全屏路由，
    带滑入动画与关闭键。
- 小基面板「全部功能」改为裸图标：
  - 去掉磁贴渐变底、描边、阴影；只保留 3D 图标 + 分类色柔光 + 文字；
  - 默认「分类」：学习 / 成长 / 社区 / 小基与智能体 / 工具 / 账号；
  - 可切「全部」：单组裸图标网格；手机 4 列、平板 5 列；
  - 23 个入口全部渲染，未接入口保持半透明。
- 新增 4 个 3D 黏土图标（AI 生成 + 白底抠图，200×200 透明）：
  `game.png`（校园城堡）、`projects.png`（项目板）、
  `materials.png`（课程资料）、`classroom.png`（麦克风 + 笔记本）；
  已在 `features.dart` 映射，原 Material 图标仅作加载失败兜底。
- 验证：`flutter analyze` 无新增；`flutter test` **184 项全过**
  （新增首页左右展开用例）；Windows Release 与 Android release 构建通过。
- **2026-12-14 气泡模式交互修正**：
  - 小基形象与快捷问题固定，不随气泡变长移动；气泡最高 320 /
    可视高度 32%，长回复只在气泡内滚动；
  - 普通聊天与「派活」都不自动切列表；行动卡（计划 / 评估 / 出题）只在
    列表渲染，气泡模式显示对应说明 +「查看卡片」按钮，用户点击才切列表；
    `agentGenerate` 走 `/community/xiaoji/agent-generate`；
  - 切列表、点输入框都落到底部；气泡模式点输入框滚到回复末尾；
  - ListView 懒加载的 `maxScrollExtent` 会逐帧修正，
    `_jumpToBottom()` 改为多帧补跳，避免停在倒数第二条；
  - 验证：`flutter test` **237 项全过**（新增首页气泡滚动 / 列表落底 /
    气泡出题不跳列表用例），`flutter analyze` 仅 2 条既有 info。
  - 同日追加：聊天列表（普通气泡与行动卡）去掉小基消息左侧 30px 头像，
    消息直接贴左；气泡模式中央大形象不变。
  - 同日追加：首页左右留白改为按 `EdgeNavDock` 实际宽度计算：
    `dockInset = (272 + 64) * scale + 24`，右侧栏 280 + 24，左右取最大；
    1440×900 时 inset 由 280 变为 360，轮盘不再压到小基 / 聊天内容。

### 5.37 资源库掌握度看板紧凑化（2026-12-08）

- 问题：资源库顶部掌握度看板用 `Wrap` 竖排 4 张 200/240 宽的薄弱卡 +
  「查看全部」，手机上会占掉大半屏，把五个 Tab 往下挤。
- 改为：
  - 头部标题 + 统计 + 渐变色条保留；
  - 薄弱卡改成固定宽 142（宽屏 168）、高 84 的**横向单行列表**，
    4 张薄弱卡 + 1 张「全部知识点」卡，可左右滑动，不再换行；
  - 加载骨架、错误态、空态都压到 40~84 高；
  - 手机 390 宽度下顶部标题与统计行加 `Expanded / Flexible`，
    不再横向溢出。
- 验证：`flutter test` **185 项全过**（新增手机宽度资源库用例）；
  Android release 重新构建。

### 5.38 App 玻璃视觉、重命名与离线缓存（2026-12-09）

- 视觉：
  - `JzPage` 页头改为无描边玻璃条：BackdropFilter 22 + 半透明渐变 +
    顶部高光 + 底部内阴影 + 双层投影；返回键与模块图标改**裸图标**
    （不套圆角矩形）。
  - 资源库 / 掌握度看板 / 维度宇宙的自定义页头改用同一玻璃条，并补 3D
    模块图标；设置、评估中心、学情报告、评估表、学习规划、计划预览 /
    计划详情恢复玻璃页头。
  - 主题浅色 `line / lineStrong` 由 12% / 20% 黑压到 4% / 7%，
    全局去深色描边；`GlassCard` / `JzChip` 改为无描边玻璃
    （顶部高光、底部内阴影、投影）。
  - 首页右栏去掉左侧竖线，改用柔和投影；左侧轮盘两轨之间增加浅色管道底，
    并做单侧高光 / 背光 / 投影（凸起圆管）。
- 重命名：
  - 随堂记录会话、课程、小组项目、项目任务支持重命名；
    桌面 / 手机横屏双击、手机竖屏长按，提示文案随形态切换。
  - 随堂记录列表不返回 `version`，重命名前先取详情，再带
    `base_version` 调 PATCH。
  - 资料（文件条目）后端暂无改名接口，本轮不支持。
- 离线缓存：
  - `core/local_cache.dart` 按 userId 分目录缓存；单条 ≤4MB、最多 240 个
    文件、按 mtime 淘汰；测试环境（`FLUTTER_TEST`）自动短路。
  - 缓存范围：课堂列表 / 详情（剥掉 data URL 图片）、课程 / 资料列表与详情、
    项目列表 / 详情 / 讨论 / 任务 / 成果 / 活动、考纲列表。
  - 列表先读缓存再刷网络；网络不可达（`ApiException.statusCode == null`）
    时回退缓存，页头下方显示「离线模式 · 显示上次登录的数据」。
- 验证：`flutter test` **190 项全过**；Android 竖屏长按与横屏双击提示
  均已真机确认。

### 5.39 学习资料（本地资料库，2026-12-09 P1）

- 定位：原「课程资料」升级为「学习资料」；所有上传文件、课堂资料与
  生成题目汇聚到本地库。App 路由 `/library`；旧 `/materials` 保留只读。
- 本地存储：SQLite（items / topics / item_topics / library_events）+
  内容寻址文件库；按 sha256 去重；不写后端表。可导出/导入 `.jzlib`
  （VACUUM INTO + zip；同 hash 跳过）。
- AI：
  - `POST /library/analyze`：正文 → AI 标题 / 摘要 / 概述 / 修改指引 /
    标签 / 知识点；**不使用原始文件名当标题**；失败用正文首行兜底并按
    「待归类」重试。
  - `POST /library/rewrite`：仅纯文本，模式 format / polish / outline /
    shorten；结果由用户确认后另存为新资料。
- 主题：知识点/类目先规范化（「集合的定义」→「集合」，「数学/集合」→
  「数学」）；同主题合并；≥3 子主题且 ≥5 条目才向上生成上位主题；
  不同类保持独立；层级 ≤3。
- 查看：图片原图；文本全文；PDF / Office 用解析后的全文**文本预览**；
  非图片且无可读文本的文件拒绝入库（清理已复制文件）。
- 入库入口：学习资料页上传、上传出题、随堂记录本课资料；生成题目全量
  入口后续补。页面驻扎智能体的入库提示卡待 P3。
- 限制：当前 UI 为列表 + 主题 chips；用户要求的「正常文件/文件夹」形态
  （桌面左右两栏、手机下钻、磁盘可读镜像）列为 P1.5。

### 5.40 个人中心对齐网页版（2026-12-09）

- 对齐网页 `/profile` + `CommunityProfileCard`：深色「学习成果卡」，
  固定深色不跟随四轴主题；`CustomPainter` 还原网页 SVG 的几何底图
  （三角 / 菱形 / 圆环 / 对角线 / 光点）与两处光晕。
- 卡内：品牌头（JZ logo / 时间）、头像环、昵称 / 账号 / 简介、
  Lv（等差数列等级）/ 段位符号 / 积分 / 信誉、总积分 / 学习天数 /
  成就数 / 打卡天数、知识点掌握彩色网格、成就展示（优先 25 张成就图）、
  近期动态、邮箱、7 项学习画像、页脚。
- 卡外：编辑资料与设置、重新填写偏好问卷、退出登录；
  学习数据入口（学情报告 / 评估表 / 维度宇宙）独立卡。
- 最大宽度 620（与网页容器一致）；宽屏 3 列、手机 2 列。
- 验证：`flutter analyze` 仅 2 条既有 info；`flutter test` **195 项全过**；
  Windows Release 登录后截图核对。

### 5.41 外部分享与公开页（2026-12-11 S1）

- 目标：把题目 / 题集 / 漫画 / 视频 / 课堂笔记摘要分享到微信、QQ 等
  外部应用；好友点链接进入免登录公开页，可答题 / 翻漫画 / 播视频，
  页面提供「下载 App」。
- 后端：
  - `share_links` 表（`backend/sql/share_links.sql`，幂等）：
    `token`、`type`、`target_id`、`owner_id`、`title`、`expires_at`、
    `revoked_at`、`view_count`；RLS 只给 service_role，客户端不直连。
    ⚠️ 必须带 `grant select, insert, update, delete ... to service_role`；
    只建表不授权会报 42501（2026-12-11 首次执行时踩到，已补进 SQL）。
  - `POST /share/links` / `GET /share/links` / `DELETE /share/links/{id}`：
    登录后创建 / 列表 / 撤销；默认 30 天，最多 365 天。
  - `GET /share/{token}`：公开读取；校验 token、过期、撤销；
    按类型脱敏：
    - 题目：题干 / 选项 / 答案 / 解析，不带 `user_id`、掌握度、错题标记；
    - 题集：题集名 + 前 60 道题；
    - 漫画书 / 漫画节：页 / 分镜 / 气泡 / 知识卡，不带生成 key 与
      `requester_id`；
    - 视频：标题 / 音轨 / 讲稿，不带 `owner_user_id`；
    - 课堂笔记：摘要 / 提纲 / 知识点 / 待办，**不带转写、页面图、录音**。
  - `POST /share/{token}/view`：浏览计数。
  - `GET /download/JIZHI-android.apk` + `GET /download/android/latest`：
    Android 安装包稳定地址（文件放在 `backend/static/downloads/`；
    2026-12-11 本机已放入最新 APK，HEAD / GET 实测 200，尚未上传生产）。
- Web（**已部署 Vercel 生产**：`/s/testtoken` 200）：
  - 公开路由 `/s/:token`（`meta.requiresAuth=false`）；
  - 视觉：深空蓝 + 毛玻璃（`backdrop-filter` 24–28px），品牌蓝渐变按钮，
    不使用浅色纸面；题目 / 漫画 / 笔记 / CTA 共用同一套玻璃圆角；
    容器 / 卡片用 `min()` + `100%` 弹性伸缩，按钮 `flex: 1 1 150px`，
    520px 以下 CTA 纵向堆叠；
  - 题目 / 题集：`ShareQuestion` 组件，先作答再展开答案与解析；
  - 漫画：页 → 行 → 分镜 → 气泡，逐页阅读，知识卡可自测；
  - 视频：复用 `VideoLessonPlayer` 播放音轨与讲稿；
  - 课堂笔记：摘要 / 提纲 / 知识点 / 待办；
  - 底部固定下载 CTA；微信内置浏览器提示「在浏览器中打开」。
- App：
  - 新增 `core/share_service.dart`：创建链接后调系统分享（`share_plus`）；
    桌面端复制链接并弹窗；
  - 入口：做题结果卡「分享这道题」、漫画阅读器、视频详情「分享」、
    题集卡片「分享」、课堂笔记页「分享笔记摘要」。
- **2026-12-11 已上线生产**：`share_links` 授权补跑；后端
  `/share/*` 与 `/download/android/*` 部署完成，生产 API 338 → 346 条；
  Web `/s/:token` 发布 Vercel；无 token 创建 401、随机 token 读取 404；
  APK 125.09MB 已上传，HEAD 200；公开读取冒烟 200、临时行已清理。
- 未完成：线上用真实账号从 App 分享一条内容做最终端到端验收；
  深链「打开 App」与微信自定义卡片放 S2。

### 5.42 App 社区对齐网页版（2026-12-11，同日排版升级）

- 布局：
  - 宽屏 ≥900 左侧社区导航栏（图标 + 文字 + 好友角标），内容 860 居中；
  - 窄屏顶部图标胶囊 Tab；页头标题 / 副标题随 Tab 切换；
  - 动态页顶部发布条；动态卡加大重排（头像 18、标题 16.5、
    正文 14、圆角 18、阴影 + 分割线、图片最大 220）。
- 滚动与分页：
  - 每个 Tab 独立 `ScrollController`，切换 / 从详情返回保留位置；
  - 已加载 Tab 切回不重复请求；
  - 动态 / 收藏 / 我的发布 12 条/页，距底部 320px 自动加载，
    保留「加载更多」兜底；列表支持下拉刷新。
- 好友页：
  - 「好友列表 / 好友请求 / 搜索用户」三段切换，请求数显示在标签；
  - 好友卡显示账号与在线状态点，支持删除好友
    （`DELETE /community/friends/{id}`）；
  - 搜索结果显示「已是好友 / 已发送 / 加好友」；
  - 主 Tab「好友」显示请求 + 未读私聊角标
    （`GET /community/sidebar-badges`）。
- 排行榜：
  - 前三名奖牌、账号、段位符号与段位色、本人「（我）」标记；
  - 点行进入 `/community/user/{id}`；空态「去加好友」。
- 动态：
  - 每条动态「更多」菜单：举报（所有人）/ 删除（自己的）；
  - 举报弹窗 → `POST /community/report`；
  - 动态流 / 收藏 / 我的发布支持 20 条/页「加载更多」。
- 动态详情页同步更多菜单与举报。
- 修复：举报弹窗的 `TextEditingController` 在外层 `showDialog` 返回后
  立即 dispose，退场动画触发「used after disposed」；已抽成独立
  `ReportDialog` StatefulWidget 自持 controller。
- 验证：新增 `test/community_align_test.dart` 4 项（含切 Tab 滚动位置保持）；
  `flutter test` **222 项全过**；`flutter analyze` 仅 2 条既有 info。
- 未做：APK 未重建；动态内联评论仍走详情页（移动端适配）。

### 5.43 扫码登录（2026-12-11）

- 需求：电脑 App / 网页登录页显示二维码；手机 App 扫码确认，
  电脑自动登录。
- 后端：
  - `backend/sql/qr_login.sql`：`qr_login_sessions`
    （qr_id / poll_token_hash / status / user_id / device_name /
    expires_at / scanned_at / approved_at / consumed_at）。
  - `POST /auth/qr-login/create`：120 秒二维码；返回 `qr_id`、
    `poll_token`（只给创建者，不进二维码）、PNG data URI；
  - `GET /auth/qr-login/{qr_id}?poll_token=`：轮询；approved 时返回
    自签 JWT + 用户资料，并原子消费，只能取一次；
  - `POST /auth/qr-login/{qr_id}/scan|approve|reject`：手机登录后
    扫码、确认或取消；确认绑定当前手机账号。
- Web：
  - 登录页新增「扫码登录」Tab（`QrLoginPanel.vue`）；
    显示二维码、状态、倒计时与刷新；approved 后写入 auth store 并跳转。
- App：
  - 桌面登录页新增「扫码登录」Tab（`QrLoginPanel`）；
  - 手机设置 → 账号安全 →「扫码登录电脑」→ `/qr-scan`：
    `mobile_scanner` 相机扫码 → scan → 确认弹窗 → approve / reject；
  - `parseQrLoginToken` 兼容 https / jizhi:// / 纯 token。
- 验证：后端 `tests/test_qr_login.py` **17/17**；
  Flutter `flutter test` **226 项全过**（新增扫码解析 4 项）；
  `flutter analyze` 仅 2 条既有 info；Web build 通过并发布。
- **2026-12-11 已上线**：执行 `qr_login.sql`、重启 uvicorn 后，
  生产 API **346 → 351 条**，`POST /auth/qr-login/create` 返回二维码 PNG；
  用户实测扫码登录成功。
- 扫码页 UI 二代：四角扫描框 + 扫描线动画 + 柔光、底部毛玻璃提示卡 +
  手电筒、识别中遮罩、相机权限失败玻璃卡 + 重试、确认弹窗安全说明。

### 5.44 网页图标对齐 App（2026-12-11）

- 登录页 Tab 统一加 FontAwesome 图标：
  用户登录 `fa-user`、扫码登录 `fa-qrcode`、管理员登录
  `fa-shield-halved`、用户注册 `fa-user-plus`；选中 Tab 图标加深。
- 社区侧栏图标对齐 App 社区导航栏：
  动态广场 `fa-newspaper`、好友 `fa-user-group`、排行榜
  `fa-ranking-star`、收藏 `fa-bookmark`、我的发布 `fa-pen-to-square`。
- 轮盘图标同步：网页 3D 图标唯一来源改为 App
  `assets/icons/sidebar`，新增 `npm run sync:icons`
  （`scripts/sync-icons.mjs`；`JZ_APP_ICONS` 可覆盖源目录），
  并挂到 `prebuild`，本地每次 `npm run build` 自动同步；
  补齐 `classroom.png` / `materials.png` / `projects.png` / `game.png`。
  主侧栏轮盘与边缘轮盘加入「随堂记录」；「项目协作」「学习资料」
  暂无网页页面，图标就位但不加入口。
- 图标 URL 带 `?v=<图标内容哈希>`（`sync-icons.mjs` 生成
  `src/utils/icon-version.js`），破解 `/assets/*` 一年 immutable 缓存；
  版本变化后浏览器才会重新拉图。
- 验证：`npm run build` 通过；Vercel 重试后发布成功，线上 Login chunk
  含 `fa-qrcode` / `login-tab-label`，`classroom.png` 200，
  Home chunk 带 `?v=`。

### 5.45 全局离线优先与加载优化（2026-12-14）

> 详细设计与优先级见 `docs/offline_first_design.md`。

- **优先级**：P0（小基首页 / 随堂记录 / 课程资料 / 项目 / 学情 / 评估表 /
  消息 / 个人中心 / 首页侧栏）先做；P1（计划 / 错题本 / 词库 / 资源库 /
  社区 / 视频）由全局 GET 缓存兜底；管理后台与下载不进缓存；AI 对话与判分
  不进写队列。
- `core/local_cache.dart` v2：内存 + 磁盘双层；写入先同步更新内存再落盘，
  `peek` 同步命中、`updatedAt` 可查；`onWentOnline / onWentOffline` 只在
  状态切换时触发。
- `core/api_client.dart`：
  - Session 注入 `userIdProvider`；成功 GET 写穿缓存（按用户隔离，键为
    路径 + 排序 query 的双 32 位哈希）；
  - 已知离线：内存 → 磁盘 → 直接返回，不触网；在线网络失败回退缓存并
    `markOffline`；业务 4xx/5xx 不回退；
  - 同用户同 URL 并发 in-flight 去重；
  - `/health`、`/openapi.json`、`/admin/*`、`/download/*` 不缓存；
  - `cachedGet(path, query)` 只读缓存，供页面两段式加载。
- `core/offline.dart`：
  - `OfflineStatus`：offline / syncing / pending / lastSyncedAt / reconnected；
  - `OfflineQueue`：按用户持久化；同 dedupeKey 合并（Map 合并）；
    顺序补传，网络失败 / 5xx / 408 / 429 保留并停止，其它 4xx 丢弃继续；
  - `OfflineSync`：接管 ApiClient 网络钩子；启动即探测 `/health`，
    离线后每 3s 探测；恢复触发 reconnected + 补传；前台恢复时同样处理；
  - `offlineWrite()`：小基设置 / 昵称 / 简介 / 学习信息 / 外观 / 通知设置
    的幂等写统一入口。
  - `OfflineWarmup`：登录后约 450ms 后台预热 P0/P1 高频 GET。
- 页面接入：小基历史 / 个人中心 / 首页侧栏 / 消息中心 / 学情报告 /
  评估表 `cachedGet` 先上屏再刷新；随堂记录 / 课程资料 / 项目已有缓存 +
  内存层即时命中；这些页面刷新时不再把旧内容换成转圈，失败保留旧数据；
  监听 `reconnected` 自动刷新；小基已知离线时拦截发送并保留输入。
- `JzPage` 顶部胶囊：离线模式 / 待同步 N 条 / 正在同步…（按状态组合）。
- 验证：App `test/offline_core_test.dart` **6/6**；全量 Flutter
  `flutter test` **245 项全过**（237 → 245）；`flutter analyze` 仅 2 条既有 info。

---

## 6. 后端 API 参考

> 全部端点挂 `https://api.jizhi-learn.com`。
>
> **线上路由数**：2026-10-17 实测 `openapi.json` 为 **252 条路径**。
> **开发仓库当前是 253 条** —— 新增 10-17 的 `/community/xiaoji/video-quota`，**尚未部署**。
> 路由数是判断线上跑的是哪个版本最快的办法。
>
> 除公开端点外都需要 JWT，身份校验在 FastAPI 层（`verify_user_match`）。
> ⚠️ **哪些是公开的，以测试里的 `ALLOW_PUBLIC` 登记为准** —— 那不是一份手写清单，
> 而是「要公开就得显式登记，否则测试失败」逼出来的（见 9.5）。

### 6.1 学科计划 API

全部端点挂载在 `/subject-plan` 下（`backend/routers/subject_plan.py`）。

#### 6.1.1 考纲列表

```
GET /subject-plan/syllabi?user_id={optional}
```

**响应**：
```json
{
  "syllabi": [
    {
      "id": "cet4",
      "name": "CET-4 英语四级",
      "abbr": "C4",
      "color": "#409eff",
      "description": "全国大学英语四级考试...",
      "intro": "四级考试是大学生英语能力的基准线...",
      "suitable_for": "在校大学生、专升本考生、社会考生",
      "has_plan": true,
      "plan": {
        "id": "uuid",
        "goal_score": 500,
        "period_days": 60,
        "daily_minutes": 90,
        "status": "active",
        "created_at": "2026-07-15T10:30:00Z"
      },
      "question_count": 1098,
      "question_types": ["choice", "choice_multi", "fill", ...],
      "question_types_enabled": ["choice", "choice_multi", "fill", ...],
      "dimensions": [
        { "name": "词汇", "category": "vocabulary", "count": 98 }
      ],
      "languages": ["python"],
      "target_count": 1000,
      "max_score": 710,
      "pass_score": 425,
      "exam_papers": [                    // 12 套真题卷元数据（disabled 标注不可练卷面）
        { "name": "2024年6月真题", "file": "cet4_2024_06.json", "available_score": 568 }
      ]
    }
    // ... 16 more
  ]
}
```

**说明**：`user_id` 可选。传入时尝试批量查询该用户在每个考纲下的活跃计划（1 次 Supabase 请求），失败时降级为无计划状态。

#### 6.1.2 考纲详情

```
GET /subject-plan/syllabi/{syllabus_id}?user_id={optional}
```

返回考纲完整信息 + 用户计划摘要 + 诊断结果。

#### 6.1.3 题库查询

```
GET /subject-plan/syllabi/{syllabus_id}/questions
  ?user_id=xxx
  &category=vocabulary
  &sub_category=高频核心词
  &question_type=choice
  &difficulty=3
  &search=adopt
  &limit=20
  &offset=0
  &random_order=true
```

**响应**：`{ "questions": [...], "total": 98 }`

**实现**：所有筛选和搜索在 Python 内存中完成 (`local_question_bank.query()`)，零网络延迟。`search` 参数同时匹配 `content.stem` 和 `kp_name` 字段（忽略大小写）。

#### 6.1.4 诊断题目抽取

```
GET /subject-plan/syllabi/{syllabus_id}/diagnosis/start
```

无需认证。返回按 `diagnosis_config` 配置随机抽取的题目组合。

#### 6.1.5 提交诊断

```
POST /subject-plan/syllabi/{syllabus_id}/diagnosis/submit
Content-Type: application/json
Authorization: Bearer <token>

{
  "user_id": "uuid",
  "answers": [
    { "question_id": "xxx", "user_answer": "A", "time_spent": 45 },
    { "question_id": "yyy", "user_answer": "译文...", "time_spent": 120 }
  ],
  "preferences": {
    "goal_score": 500,
    "period_days": 60,
    "daily_minutes": 90
  }
}
```

**响应**：
```json
{
  "plan_id": "uuid",
  "plan_name": "CET-4 60天冲刺计划",
  "accuracy": 57,
  "correct_count": 8,
  "total_count": 14,
  "already_exists": false
}
```

**防重复**：若该考纲已有活跃计划，直接返回已有 `plan_id` 且 `already_exists: true`。

#### 6.1.6 计划 CRUD

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/plans/{plan_id}?user_id=` | 获取计划详情 + 诊断结果 |
| PUT | `/plans/{plan_id}?user_id=` | 更新计划字段 (name/goal/daily_minutes/status) |
| DELETE | `/plans/{plan_id}?user_id=` | 删除计划 (Cascade: 关联任务/记录/掌握度由 DB 级联删除) |

#### 6.1.7 每日任务

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/plans/{plan_id}/tasks?user_id=` | 全部任务列表 |
| GET | `/plans/{plan_id}/tasks/today?user_id=` | 今日任务 + 题目 (去重分配) |
| GET | `/plans/{plan_id}/done-ids?user_id=` | 已完成题目 ID 集合 |
| GET | `/plans/{plan_id}/question-states?user_id=` | 每题作答状态 (薄弱/待巩固/优势) |
| GET | `/plans/{plan_id}/questions-count?user_id=` | 答题统计 (总数/已做/正确/正确率) |

#### 6.1.8 提交答案

```
POST /subject-plan/plans/{plan_id}/submit
Authorization: Bearer <token>

{
  "user_id": "uuid",
  "plan_id": "uuid",
  "question_id": "id",
  "user_answer": "A",
  "source": "daily",
  "task_id": "uuid (optional)",
  "time_spent": 45
}
```

**响应**：
```json
{
  "is_correct": true,
  "ai_feedback": null,
  "correct_answer": "A",
  "explanation": "adopt 意为「采纳」..."
}
```

**批改逻辑**：

| 题型 | 判对错方式 | AI 介入 |
|------|-----------|---------|
| `choice`, `choice_single` | 规范化选项字母 → 精确比较 | 否 |
| `choice_multi`, `choice_indefinite` | 解析多选集合 → 集合相等比较 | 否 |
| `fill` | 去空白 + 小写 → 精确匹配 | 否 |
| `cloze` | 与答案列表逐一比较 | 否 |
| `calculation` | 浮点数容差 1e-6 比较 | 是（备选） |
| `translation`, `essay` | — | **是**（DeepSeek 0.3 温度批改） |
| `short_answer`, `case_analysis` | — | **是** |
| `teaching_design`, `analysis` | — | **是** |
| `programming` | 有测试用例→沙箱执行；无→AI | **是**（降级） |

#### 6.1.9 掌握度与错题

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/plans/{plan_id}/mastery?user_id=` | 知识点掌握度列表 |
| GET | `/plans/{plan_id}/mistakes?user_id=&limit=&offset=` | 该计划错题本（含题目详情） |
| GET | `/mistakes/overview?user_id=` | 跨计划错题总览统计 |
| GET | `/mistakes/practice?user_id=&limit=10` | 跨考纲随机错题练习 |

#### 6.1.10 代码判题

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|
| GET | `/code/languages` | 返回可用语言列表及状态 | 否 |
| POST | `/code/run` | 运行代码（自定义输入），返回 stdout/stderr | 否 |
| POST | `/code/submit` | 提交判题：逐测试点执行 → AC/WA/TLE/RE | 否 |

**`POST /code/submit` 请求**：
```json
{
  "user_id": "",
  "plan_id": "",
  "question_id": "algo-ds-binary-search-001",
  "syllabus_id": "algorithm-ds",
  "language": "python",
  "code": "def binary_search(arr, target):\n    ...",
  "source": "daily",
  "task_id": null
}
```

**`POST /code/submit` 响应**：
```json
{
  "is_correct": false,
  "score": 75,
  "passed_points": 75,
  "total_points": 100,
  "test_results": [
    { "index": 1, "description": "基本查找", "status": "AC",
      "passed": true, "points": 25, "earned": 25,
      "stdout": "3\n", "stderr": "" },
    { "index": 2, "description": "边界值测试", "status": "WA",
      "passed": false, "points": 25, "earned": 0,
      "stdout": "-1\n", "stderr": "" },
    { "index": 3, "description": "大数组测试", "status": "TLE",
      "passed": false, "points": 25, "earned": 0,
      "stdout": "", "stderr": "执行超时 (5s)" },
    { "index": 4, "description": "空数组", "status": "AC",
      "passed": true, "points": 25, "earned": 25,
      "stdout": "-1\n", "stderr": "" }
  ],
  "passed_count": 2,
  "total_count": 4,
  "language": "python",
  "has_test_cases": true,
  "supported_languages": ["python", "cpp", "java"]
}
```

#### 6.1.11 公共查询

```
GET /subject-plan/questions/by-ids?ids=id1,id2,id3&syllabus_id=cet4&user_id=
```

无需认证。按 ID 列表从本地题库精确取题，用于做题页加载多道题目。

### 6.2 认证 API

全部在 `backend/routers/auth.py`，前缀 `/auth`。

#### 邮箱认证

```
POST /auth/send-code          # 发送邮箱验证码 (速率限制: 60s/次/IP)
POST /auth/register           # 邮箱 + 验证码 + 密码 → 创建 Supabase Auth 用户 + profile
  # {email, password, code, nickname?,
  #  agreed_service, agreed_privacy, adult_confirmed, legal_version}
  # 三项同意不全 → 400；通过后写 user_actions(action_type=legal_consent)
POST /auth/login              # 邮箱/账号 + 密码 → JWT token + 用户资料
POST /auth/logout             # 登出
PUT  /auth/update-password    # 修改密码 (需验证旧密码)
```

**验证码生命周期**：
- 生成：6 位数字，存入 `email_verification_codes` 表
- 有效期：10 分钟 (`expires_at = now + 600`)
- 状态：`used` 字段标记是否已使用
- 约束：注册前需先发送验证码 (`POST /send-code`)，新请求会先删除旧记录

#### 个人资料

```
GET  /auth/profile/{user_id}                  # 公开查询
PUT  /auth/update-nickname                    # 改昵称
PUT  /auth/update-bio                         # 改简介
PUT  /auth/update-learning-info               # 更新学习阶段/年级/专业/偏好
POST /auth/upload-avatar/{user_id}            # 上传头像 (200×200 PNG)
PUT  /auth/status?user_id=&status=            # 更新在线状态 (online/offline/invisible)
```

#### 微信登录 / 账号（2026-09-28 重构后）

```
POST /auth/wx-login                           # 小程序 code 换 JWT；openid 查不到则**当场建号**
POST /auth/set-credentials                    # 补真实邮箱 + 密码（只对占位邮箱账号开放）
GET  /auth/account-status                     # 客户端据此决定显示「修改密码」还是「设置邮箱和密码」
GET  /auth/wechat/user/{user_id}              # 查询用户 (本地缓存回退)
GET  /auth/shortcuts/{user_id}                # 读快捷键绑定（不返回默认值，默认键在前端注册表）
PUT  /auth/shortcuts                          # 全量保存快捷键绑定
```

**`/auth/wx-login` 返回值**：已有账号与首次登录**返回同一种形状** ——
`{ access_token, user, need_bind: false }`。首次登录时后端已静默建号（占位邮箱
`wx_{openid}@miniapp.local`），所以 `need_bind` 恒为 `false`。

> ⚠️ **已删除的 4 个扫码端点**（历史，勿再引用）：
> `GET /auth/wechat/qrcode`、`GET /auth/wechat/bind-qrcode`、
> `GET /auth/wechat/callback`、`GET /auth/wechat/poll/{poll_token}`
> —— 连同它们的轮询返回值语义（`ready` / `bound`）一起移除。**路由数 22 → 18**。
> 原因见 5.11.0。

**扫码登录（2026-12-11，与上面已删除的微信扫码无关）**：

```
POST /auth/qr-login/create                  # {device_name} → qr_id/poll_token/QR PNG
GET  /auth/qr-login/{qr_id}?poll_token=     # pending/scanned/approved/rejected/expired
POST /auth/qr-login/{qr_id}/scan            # 手机登录后上报 scanned
POST /auth/qr-login/{qr_id}/approve         # 手机确认，绑定当前账号
POST /auth/qr-login/{qr_id}/reject          # 手机取消
```

- 120 秒过期；`poll_token` 只给创建者、库里只存 hash；
  approved 后自签 JWT + 用户资料只能取一次（原子消费）。
- 需先执行 `backend/sql/qr_login.sql`。

### 6.3 管理后台 API

全部在 `backend/routers/admin.py`，前缀 `/admin`，需要 admin/super_admin 角色。

#### 仪表盘
```
GET /admin/dashboard
→ { total_users, today_new_users, total_questions_done, today_questions_done,
    pending_reports, pending_feedback, total_plans }
```

#### 用户管理
```
GET  /admin/users?search=&status=active|banned&page=1&page_size=20
GET  /admin/users/{user_id}                             # 详情+统计(计划数/答题数/帖子数)
PUT  /admin/users/{user_id}/status { is_active: bool }    # 封禁/解封
PUT  /admin/users/{user_id}/admin  { is_admin: bool }     # 设/撤管理员 (仅超管)
```

#### 内容审核
```
GET  /admin/reports?status=pending|resolved|dismissed&page=1&page_size=20
PUT  /admin/reports/{id}/resolve { status, admin_note }
GET  /admin/feedback?status=&page=&page_size=
PUT  /admin/feedback/{id} { admin_note }
GET  /admin/qa?status=&page=&page_size=
PUT  /admin/qa/{id} { admin_note }
```

#### 题库管理
```
GET    /admin/questions?category=&syllabus_id=&search=&page=1&page_size=20
GET    /admin/questions/{question_id}
POST   /admin/questions?syllabus_id=cet4 { ...题目字段 }
PUT    /admin/questions/{question_id} { ...字段 }
DELETE /admin/questions/{question_id}
POST   /admin/questions/import?syllabus_id=cet4 { questions: [...] }
```

#### 公告管理
```
GET    /admin/announcements                              # 全量 (含未激活)
GET    /admin/announcements/active                       # 公开 (无需管理员)
POST   /admin/announcements { title, content, image_url, is_active }
PUT    /admin/announcements/{id} { ... }
DELETE /admin/announcements/{id}
```

#### 其他
```
GET  /admin/logs?action=&page=&page_size=                # 审计日志
GET  /admin/settings                                      # 系统配置信息
POST /admin/upload-image                                  # 图片上传 (≤5MB, PNG/JPEG/GIF/WebP)
```

### 6.4 对话 API

前缀 `/chat`（`backend/routers/chat.py`）：

```
POST /chat/send { messages, intent, user_id }   # 流式对话主端点 (SSE)，按 intent 路由
POST /chat/title { messages }                    # 从首轮对话生成标题 (≤20 字)
POST /chat/vision { image_url, question }# 图片识别 (DeepSeek V4.1 Flash)
```

### 6.5 小基语音助手 API

前缀 `/community/xiaoji`（`backend/routers/community/xiaoji.py`，主路由，全部需登录）：

```
POST /community/xiaoji/chat                # 文字聊天 (千问 qwen-flash，最近 10 条上下文)
POST /community/xiaoji/vision              # 图片理解 (千问 qwen3.8-flash)
GET  /community/xiaoji/messages            # 聊天记录 (asc；?search= 模糊搜索 ilike.*kw*)
GET  /community/xiaoji/config              # 获取配置 (?user_id=)
PUT  /community/xiaoji/config              # 更新配置 (查→PATCH / 无→INSERT Upsert)
POST /community/xiaoji/evaluate-question   # 单题 AI 批改
POST /community/xiaoji/evaluate-question-steps  # 结构化过题（4 步 JSON，Flutter）
POST /community/xiaoji/reasoning-summary   # 查看思路：框架化思路（配额）
  # {question, answer} → {summary, structured:{meta, gist, sections[],
  #   tradeoffs[], boundary[], answer, next}}；structured 可为 null
POST /community/xiaoji/evaluate-set        # 题集 AI 评估
POST /community/xiaoji/evaluate-question-stream  # 流式批改 (SSE)
POST /community/xiaoji/tts / asr           # 语音合成/识别 (讯飞)
POST /community/xiaoji/video-analyze       # 视频分析 (有序多图：每 10 帧一批 + 滚动摘要；单次 ≤2 分钟/120 帧，每日 5 分钟/300 帧)
GET  /community/xiaoji/video-quota         # 今日视频额度 (北京时间零点重置)
```

> 视频分析限额：单次 ≤120 秒、每 1 秒 1 帧（≤120 帧）；每用户每天 300 秒（300 帧）。
> 理解方式：后端按时间顺序每 10 帧一批送入多图视觉模型，每批带上一段滚动摘要，
> 要求当作连续视频理解、不逐帧描述；最后整体综合，不逐段复述。
> 服务端按帧数计量（每帧 1 秒），不信任客户端上报时长；用量写 `user_actions`
> （`action_type=xiaoji_video_analyze`，`metadata.seconds/frames/duration`），同一用户用
> `asyncio.Lock` 串行检查+记账。全部分段失败返回 502；部分失败返回 `frames_ok/frames_total`；
> 只有分析成功才记额度。
> 视频留存：用户消息存 `image_url`（首帧 WebP 缩略图）和 `video_url`（Supabase Storage 原视频），
> 聊天里显示缩略图并可点击播放；上传失败或 >50MB 时标记「视频未留存」。
> 需先执行 `backend/sql/add_xiaoji_video_url.sql`，并确认 `chat-images` 桶允许视频 MIME/≥50MB。
>
> 2026-12-14：`reasoning-summary` 与 `evaluate-question-steps` 已补部署到生产
> （352 → 354 条）；此前生产缺这两条路由，点击会 404。
>
> 「查看思路」：网页与 Flutter 聊天的普通文本回复下都有入口，按需调用
> `POST /community/xiaoji/reasoning-summary`（配额 `xiaoji_chat`）；
> 服务端只要求模型输出「先判断什么 / 用了什么知识 / 怎么验证」的整理摘要，
> 不展示原始 CoT、不回灌后续对话；摘要只存在前端消息对象里，不落库。
> 计划 / 评估 / 题目 / 题集等行动卡不显示入口。
> 2026-12-14 起返回值升级为 `{summary, structured}`：structured 是
> 框架化结果（框架、段落、取舍、边界、结论、下一步），App 渲染思路卡；
> 旧客户端只读 summary 仍兼容。

前缀 `/xiaoji`（`backend/routers/xiaoji.py`，兼容层；清空记录等端点仍被前端使用）：

```
GET    /xiaoji/config/{user_id}            # 获取配置
PUT    /xiaoji/config/{user_id}            # 更新配置
GET    /xiaoji/messages/{user_id}?search=  # 聊天记录 (desc，支持搜索)
DELETE /xiaoji/message/{message_id}?user_id=  # 删除单条
DELETE /xiaoji/messages/{user_id}          # 清空全部 (前端「清空记录」按钮)
POST   /xiaoji/tts / asr                   # 语音合成/识别
WS     /xiaoji/asr-ws?token=               # 实时听写；query token 验签，
                                           # 每次连接扣 1 次 AI 配额（asr）
```
> `/xiaoji/asr-ws` 鉴权失败在 accept 前关闭（1008）；配额用尽时先 accept，
> 回一条 `{"error": "今天的 AI 识别次数已用完…"}` 再关闭。课堂录音与
> 小基语音输入共用这条 WS。

### 6.6 智能体中心 API

前缀 `/agent-center`（`backend/routers/agent_center.py`），全部需登录：

```
GET    /agent-center/overview?user_id=&days=        # 总览：KPI + 协作闭环 + 协同增益 + 路由转化
GET    /agent-center/agents/{key}?user_id=&days=    # 单智能体详情（chat/plan/generate/evaluate/xiaoji）
GET    /agent-center/agents/{key}/prefs?user_id=    # 参数读取（agent_prefs）
PUT    /agent-center/agents/{key}/prefs?user_id=    # 参数保存（批量 upsert）
GET    /agent-center/agents/{key}/tuning?user_id=   # 磨合记录（近 100 条，倒序）
POST   /agent-center/agents/{key}/tuning            # 写入磨合记录（source: manual/auto）
POST   /agent-center/tuning/run?user_id=            # 立即执行磨合规则评估
GET    /agent-center/decisions?user_id=&days=       # 调参日记（含 outcome 复盘结果）
GET    /agent-center/decisions/{id}?user_id=
POST   /agent-center/decisions/{id}/feedback        # agree / disagree / lock
POST   /agent-center/decisions/{id}/revert          # 手动回滚本次调整
POST   /agent-center/decisions/{id}/review          # 立即 7 天复盘；变差自动回滚
POST   /agent-center/debate/run?user_id=            # 开/复用一场调参圆桌
```

### 6.7 词条本 API

前缀 `/vocab`（`backend/routers/vocab.py`），全部需登录：

```
GET  /vocab/entries/{word}                          # 查词条（无则 AI 生成并全局缓存）
POST /vocab/lookups { user_id, words, touchpoint }  # 记录触点（chat_ask / xiaoji_vision，≤20 词）
POST /vocab/mastery { user_id, word, known }        # 认识/不认识打分（EWMA 熟练度）
GET  /vocab/stats?user_id=                          # 总数 / 已掌握 / 薄弱 / 平均
GET  /vocab/wordbook?user_id=&filter=               # 词条本列表（all/weak/mastered，薄弱在前）
POST /vocab/practice-set { user_id, words }         # 薄弱词定向出题（写入 questions + generation_history）
```

### 6.8 通用响应规范与错误码

| HTTP 状态 | 含义 | 响应体格式 |
|-----------|------|-----------|
| 200 | 成功 | `{ ...业务字段 }` |
| 201 | 创建成功 | `{ ...业务字段 }` |
| 400 | 请求参数错误 | `{ "detail": "描述" }` |
| 401 | 未认证 / Token 无效 | `{ "detail": "未登录，请先登录" }` |
| 403 | 无权限 | `{ "detail": "无权操作其他用户的数据" }` |
| 404 | 资源不存在 | `{ "detail": "考纲不存在" }` |
| 429 | 速率限制 | `{ "detail": "验证码已发送，请60秒后重试" }` |
| 500 | 服务端错误 | `{ "detail": "创建计划失败" }` |
| 503 | 服务不可用 | `{ "detail": "认证服务不可用" }` |

### 6.9 社区私聊 API（2026-10-30 新增）

```
WS   /community/ws?token={JWT}&peer={friend_id}
     # 鉴权失败 close(1008)；收发均为 JSON
     # 客户端 → 服务端：{"type":"ping"} / {"type":"subscribe","peer":"..."}
     # 服务端 → 客户端：{"type":"pong"} / {"type":"chat.message","message":{...}}

GET  /community/messages/{friend_id}?user_id={uid}
     # 历史消息；只查双方；同时批量标记私信与 chat.message 通知已读

POST /community/message?user_id={uid}
     # 发送私信（原有链路：敏感词 → 落库 → 通知 → WS 推送）

PUT  /community/messages/{friend_id}/read?user_id={uid}
     # 聊天框打开/收到推送时批量标记已读（私信 + 通知）
```

- `chat.message` 推送体与 `GET /community/messages/{friend_id}` 的行同形：
  `sender_id / receiver_id / message_type / content / media_url / question_id /
  question_set_id / question_data / is_read / created_at`
- `question_data` 为 jsonb；前端题目卡/题集卡统一从这里取标题、类型与内容
- WebSocket 端点不进 OpenAPI；部署后看启动路由或用测试客户端验证

### 6.10 上传任务与运行 API（2026-10-31 新增）

上传任务前缀 `/xiaoji`（`backend/routers/upload_questions.py`），
运行/任务前缀 `/agents`（`backend/routers/agents.py`），全部需登录：

```
POST   /xiaoji/upload?user_id=&batch_id=        # multipart；只落文件+入队，立即返回 job_id/run_id
GET    /xiaoji/upload/{job_id}?user_id=         # job + seeds（解析进度/可出题点）
POST   /xiaoji/upload/{job_id}/confirm          # {seed_ids,count,types,difficulty,mode}
POST   /xiaoji/upload/{job_id}/generate         # 条件更新 confirmed→queued 后入 arq
GET    /xiaoji/upload/{job_id}/result           # 题集 + 题目 + 生成统计
POST   /xiaoji/upload/{job_id}/cancel           # 取消（统一转发到任务取消）
DELETE /xiaoji/upload/{job_id}                  # 解析/生成中返回 409；其余取消后删 job+run+临时文件

GET    /agents/runs?user_id=&limit=&workflow_key=&active=true
                                                # 任务中心/智能体中心共用列表
GET    /agents/runs/{run_id}                    # run + steps + messages
GET    /agents/runs/{run_id}/events             # SSE（fetch + Authorization）
POST   /agents/runs/{run_id}/cancel             # DAG run 或上传任务统一取消
POST   /agents/runs/{run_id}/pause              # 排队态直接暂停；上传生成在题目边界停
POST   /agents/runs/{run_id}/resume             # 重新排队，按 queue_pos 执行
POST   /agents/runs/{run_id}/retry              # 失败/取消任务重试（已落库拒绝）
DELETE /agents/runs/{run_id}                    # 软删任务记录；运行中返回 409
POST   /agents/runs/reorder                     # {ids:[...]} 原子重排 queued/paused

GET    /agents/workflows                        # 工作流模板（含 quick / 修复环节点）
GET    /agents/defs                             # Agent / Tool 定义
GET    /agents/metrics?user_id=&days=           # 通过率/延迟/成本/降级
GET    /agents/knowledge?user_id=               # 知识源定义 + 条目数
GET    /agents/knowledge/search?user_id=&q=     # 跨知识源检索
```

- `/xiaoji/upload` 返回 `{job_id, run_id, status:"queued", filename}`；
  `run_id` 即智能体中心的 run id
- `active=true` 过滤 `queued/paused/running/awaiting_confirm/confirmed`
- 任务列表字段含 `title/link/progress/stage/input/kind/queue_pos/paused_at`；
  `input.job_id` 用于「去确认」重新打开上传小窗
- 并发上限 5（`UPLOAD_MAX_ACTIVE_PER_USER`）；超出返回 429。
  **执行**按每用户串行：同一用户同时只跑一个任务，排队任务按 `queue_pos`
  依次执行（见 5.23.5）
- `POST /agents/runs/{id}/pause` 对 `running` 的解析/DAG/单次调用返回 409；
  这些任务只能取消。`paused` 不占 worker，也不阻塞后续排队任务
- 依赖：`agent_orchestration.sql` 已执行、Redis 与 worker 常驻

### 6.11 漫画库 API（2026-11-23 新增）

前缀 `/comic`（`backend/routers/comic.py`）；`ensure/library/books/status/pools`
不强制登录（与视频库一致），`tts` 需登录：

```
POST   /comic/ensure                 # {knowledge_key,knowledge_name,subject?,stage?,
                                     #  style?,layout?,angle?,page_count?,user_id?}
                                     # 命中复用；缺口占位+排队
GET    /comic/library?subject=&style=&q=&sort=new|hot&status=&limit=
GET    /comic/books/{book_id}        # 详情（pages / script / knowledge_card）
GET    /comic/status?knowledge_key=&subject=
                                     # ready/generating/failed + error
POST   /comic/books/{book_id}/view   # 浏览量 +1
POST   /comic/books/{book_id}/retry  # 失败/卡住重排
GET    /comic/pools                  # 画风/排版/角度/学科/声线池
POST   /comic/tts                    # {text,voice_key,emotion?,speed?} → audio_url
```

- `ensure` 返回 `{books:[摘要], triggered:0|1}`；摘要不含 `pages`，详情才拉全书。
- 唯一格 `(subject, knowledge_key, style, layout, angle)`；同格已有
  `ready/generating` 直接复用，避免重复烧图。
- 2026-11-24：`layout` 新增 `auto`（自动节奏）；详情里 `pages[].layout`
  是逐页实际版式，`pages[].beat` 是页面节拍，`script.motif` 是视觉母题；
  前端生成弹窗默认 `page_count=10` + `layout=auto`。
- `POST /comic/tts` 单条 ≤200 字；按 `voice_key` 固定角色声线，
  `emotion` 做音高/语速/音量微调；音频缓存到 `comic-lib/tts/`。

### 6.12 考纲漫画书 API（2026-11-24 新增）

```
POST /comic/series/ensure            # {syllabus_id, style?, angle?, user_id?}
                                     # 建书：目录+封面+排队序章；已存在则复用
GET  /comic/series?subject=&limit=   # 书架
GET  /comic/series/{series_id}       # 书详情（outline + chapters + sections 摘要）
POST /comic/series/{series_id}/view  # 浏览量 +1

GET  /comic/sections/{section_id}    # 节详情（pages/script/knowledge_card + 章底图）
POST /comic/sections/{section_id}/ensure  # 排队生成这一节
POST /comic/sections/{section_id}/retry   # 失败重试
POST /comic/sections/{section_id}/view    # 浏览量 +1
```

- 节是最小生成单位；`comic_sections.knowledge_points` 是该节的旁白素材。
- `comic_chapters.backdrop_url` 是模糊后的章级阅读背景，本章所有节共用。
- 旧 `/comic/ensure|library|books/{id}` 接口保留，服务单篇知识漫画。

### 6.13 随堂记录 API（2026-12-08 v2）

> 需先在 Supabase 执行 `backend/sql/class_sessions_v2.sql`；未执行时
> draft / patch 会返回 503 并指向 SQL。旧 `/classroom/sessions` 保存/列表/
> 详情/删除仍可用。

```
POST /classroom/sessions/draft?user_id=
  # {title, duration_ms, course_id?, course_name, source, transcript[],
  #  slides[], notes{}, terms[], corrections{}}
  # → {success, session}；status=draft, version=1

GET /classroom/sessions?user_id=&limit=
  # → {items:[{id,title,duration_ms,created_at,updated_at,thumbnail,
  #           version,source,course_name,status}]}

PATCH /classroom/sessions/{id}?user_id=
  # {base_version, title?, duration_ms?, transcript?, slides?, notes?,
  #  course_id?, course_name?, status?, terms?, corrections?}
  # → {success, session}；版本不匹配 409；更新前写旧版本快照

POST /classroom/sessions/{id}/copy?user_id=
  # {title?, transcript?, notes?, corrections?, source?}
  # → {success, session}；复制当前会话为新记录，原记录不变

GET /classroom/sessions/{id}/versions?user_id=&limit=
  # → {items: [{id, version, created_at}]}

GET /classroom/sessions/{id}/versions/{version}?user_id=
  # → {version: {id, session_id, version, transcript, slides, notes,
  #             corrections, terms, created_at}}；不存在 404

POST /classroom/sessions/{id}/rollback?user_id=
  # {version, base_version}
  # → {success, restored_from, session}；先快照当前内容，再把旧快照
  #   写成 version+1；只能回滚到更早版本；版本冲突 409

POST /classroom/asr?user_id=
  # {chunks: [{seq, audio_base64, format: "wav" | "raw"}], session_id?}
  # → {success, items: [{seq, text, error}], text, ok, failed}
  # 一次 ≤12 片、单片 ≤6MB、总量 ≤24MB；按 seq 排序返回；
  # 失败分片带 error，客户端可只重试失败项；计 1 次 AI 配额

POST /classroom/sessions/{id}/reanalyze?user_id=
  # {title?, duration_ms?, transcript?, slides?, terms?, flags?}
  # → {success, analysis}；用修正后的内容走 _analyze_core
  # flags = [{scope, target, reason}]；scope 为 summary / knowledge_points /
  #         slide / terms；不传时读取会话 corrections.flags

POST /classroom/actions/questions?user_id=
  # {title, knowledge_points:[{name,category,sub_category,subject}],
  #  count_per_point, difficulty}
  # → {success, set, questions, count, errors}；≤3 个知识点

POST /classroom/actions/comics?user_id=
  # {knowledge_points:[...], style}
  # → {success, results:[{knowledge_point, subject, books, triggered, error?}]}
```

- `class_session_versions` 存旧版本的 transcript / slides / notes /
  corrections / terms；版本号单调递增，冲突不静默覆盖。
- 版本冲突由客户端提供「重新加载 / 另存副本」；副本版本从 1 开始，
  列表返回 `updated_at` 与 `source`，两端能看到最近修改与来源设备。
- 2026-12-13 已部署生产（351 → 352 条）；`/classroom/sessions/{id}/copy`
  为 P4 会话级多设备提供「另存副本」。
- 2026-12-14 已部署（354 → 357 条）：标错记录存 `corrections.flags`，
  重生成时转成提示词约束；`rollback` 先写当前版本快照再恢复旧内容，
  历史完整保留，回滚后还能再回滚回来。`versions/{version}` 返回快照全文，
  供前端预览；`/classroom/asr` 是弱网补传的批量识别入口，只做转写、不落库；
  客户端按 `seq` 拼回整节课，再由 PATCH 写入转写。
- `reanalyze` 与 `/classroom/analyze` 共用 `_analyze_core()`，不另写一套。
- 两个 actions 复用现有出题链路与漫画库 `ensure_comics`；
  App P3 学习闭环直接消费这两个接口，不另造题库 / 漫画库。

### 6.14 课程资料库 API（方向二 MVP，2026-12-08）

> 已在生产库执行 `backend/sql/course_materials.sql`（2026-12-08）；
> 若新环境未执行，courses / materials 接口返回 503 并指向 SQL。

```
POST   /materials/courses?user_id=          # {name, term?, teacher?, color?, icon?}
GET    /materials/courses?user_id=          # → {items:[course]}
PATCH  /materials/courses/{id}?user_id=     # 可选 name/term/teacher/color/icon/status
DELETE /materials/courses/{id}?user_id=

POST   /materials/upload?user_id=&course_id=
  # multipart file；≤20MB；doc_ingest 解析
  # → {material, duplicate?} / {material, versioned?}

GET    /materials?user_id=&course_id=&kind=&q=&limit=&offset=
  # → {items:[brief], total}

GET    /materials/{id}?user_id=
  # → {material:{...,content_excerpt}, versions:[], links:[]}

POST   /materials/{id}/links?user_id=
  # {target_type: class_session|question|knowledge_point|material,
  #  target_id, confidence?, confirmed?}

GET    /materials/{id}/versions?user_id=
  # → {items:[{id,version,hash,title,summary,created_at}]}
```

- MVP 不做向量库与 RAG；语义检索、引用回答、自动关联建议留到后续。
- 上传同名同课程的新文件会 version+1，旧内容写 `material_versions`；
  同 hash 直接返回 `duplicate=true`。

### 6.15 小组项目 API（方向五 MVP，2026-12-08）

> 已在生产库执行 `backend/sql/projects.sql`（2026-12-08）；
> 若新环境未执行会返回 503 并指向 SQL。所有接口校验项目成员角色，viewer 只读。

```
POST   /projects?user_id=                 # 建项目，自动写 owner 成员
GET    /projects?user_id=                 # 我参与的项目
GET    /projects/{id}?user_id=            # 项目 + role + members + activity
PATCH  /projects/{id}?user_id=            # editor / owner
DELETE /projects/{id}?user_id=            # owner

POST   /projects/{id}/members?user_id=    # owner；{user_id, role}
GET    /projects/{id}/members?user_id=

POST/GET /projects/{id}/items?user_id=    # 共享笔记/资料/课堂/题集快照
POST/GET /projects/{id}/comments?user_id= # 讨论线程
POST/GET /projects/{id}/tasks?user_id=    # 任务看板
PATCH  /projects/{id}/tasks/{task_id}?user_id=  # status: todo/doing/done
POST/GET /projects/{id}/versions?user_id= # 成果版本
GET    /projects/{id}/activity?user_id=   # 活动流

POST   /projects/{id}/ai/summarize?user_id=
  # → {summary, decisions[], todos[{title,owner,due}], open_questions[],
  #    source_comment_count}
```

- 权限：owner / editor / viewer；viewer 写操作返回 403。
- AI 提炼只返回建议；不会自动创建任务或改任务状态。

### 6.16 分享 API（2026-12-11 S1）

> 需先在 Supabase 执行 `backend/sql/share_links.sql`（含 service_role
> 授权）；未执行时创建 / 列表返回 503 并指向 SQL。`GET /share/{token}`
> 不需要登录，其余接口需要 JWT。

```
POST /share/links?user_id=
  # {type: question|question_set|comic_book|comic_section|video|classroom_note,
  #  target_id, ttl_days?=30}
  # → {success, id, token, url, title, expires_at}

GET /share/links?user_id=
  # → {items:[{id, token, type, title, url, active, expires_at,
  #            view_count, created_at}]}

DELETE /share/links/{id}?user_id=
  # 撤销（owner）；撤销后公开页 404

GET /share/{token}
  # 公开；→ {type, title, content, created_at, expires_at,
  #          app:{android, windows}}
  # 过期 / 撤销 / 不存在统一 404

POST /share/{token}/view
  # 浏览计数；失败不影响阅读
```

- 公开内容按类型脱敏：题目不带 `user_id` / 掌握度 / 错题标记；
  题集只带前 60 题；漫画不带 `requester_id` 与生成 key；
  视频不带 `owner_user_id`；课堂笔记不带转写 / 页面图 / 录音。
- `app.android` 指向 `/download/JIZHI-android.apk`，
  `app.windows` 指向 `/download/JIZHI-app.zip`。

---

## 7. 前端页面说明

### 7.1 完整路由表

| 路由 | 组件 | meta | 说明 |
|------|------|------|------|
| `/` | Redirect | `{requiresAuth:false}` | 2026-12-09 落地页下掉，直接跳 `/login` |
| `/login` | Login | `{requiresAuth:false}` | 三栏登录/注册 |
| `/s/:token` | SharePage | `{requiresAuth:false}` | 外部分享公开页：答题 / 漫画 / 视频 / 笔记摘要 + 下载 App |
| `/onboarding` | Onboarding | `{requiresAuth:true}` | 新用户引导 |
| `/home` | Home | `{requiresAuth:true}` | 首页工作台 |
| `/profile` | Profile | `{requiresAuth:true}` | 个人中心 (信息展示页) |
| `/resource-lib` | ResourceLib | `{requiresAuth:true}` | 资源库 |
| `/video-square` | VideoSquare | `{requiresAuth:true}` | 视频库广场（09-04） |
| `/video/:id` | VideoDetail | `{requiresAuth:true}` | 视频详情（点赞/收藏/评论/举报/分享） |
| `/comic-square` | ComicSquare | `{requiresAuth:true}` | 漫画库（11-23）：知识点生成、筛选、生成弹窗 |
| `/comic/:id` | ComicReader | `{requiresAuth:true}` | 漫画阅读器：竖屏/气泡朗读/知识卡自测 |
| `/evaluation-center` | EvaluationCenter | `{requiresAuth:true}` | 评估中心 |
| `/evaluation-report` | EvaluationReport | `{requiresAuth:true}` | 评估报告 |
| `/evaluation-table` | EvaluationTable | `{requiresAuth:true}` | 评估表 |
| `/career` | Career | `{requiresAuth:true}` | 生涯规划 |
| `/career/rank` | CareerRank | `{requiresAuth:true}` | 排行榜 |
| `/career/tasks` | CareerTasks | `{requiresAuth:true}` | 生涯任务 |
| `/career/achievements` | CareerAchievements | `{requiresAuth:true}` | 生涯成就 |
| `/do-question/:taskId` | DoQuestion | `{requiresAuth:true}` | 做题(旧版，带任务 id) |
| `/do-question` | DoQuestion | `{requiresAuth:true}` | 做题(旧版，无任务) |
| `/set-detail` | SetDetail | `{requiresAuth:true}` | 题集详情 |
| `/generate-from-mastery` | GenerateFromMastery | `{requiresAuth:true}` | 按掌握度生成计划 |
| `/animation-demo` | AnimationDemo | （无 meta） | 动画演示页（开发用） |
| `/vlp-debug` | VlpDebug | `{requiresAuth:false}` | 视频播放器调试页（临时） |
| `/mastery-board` | MasteryBoard | `{requiresAuth:true}` | 掌握度看板 |
| `/learning-plan` | LearningPlan | `{requiresAuth:true}` | 学习计划 |
| `/plan-preview` | PlanPreview | `{requiresAuth:true}` | 计划预览 |
| `/plan-detail/:id` | PlanDetail | `{requiresAuth:true}` | 计划详情 |
| `/profile-card` | ProfileCard | `{requiresAuth:true}` | 个人画像星图 |
| `/qa` | QAPage | `{requiresAuth:false}` | 帮助中心（08-22 公开） |
| `/message` | MessageCenter | `{requiresAuth:true}` | 消息中心 |
| `/daily-learn/:id?` | DailyLearn | `{requiresAuth:true}` | 每日学习推荐学习页（三合一：内容/题目/视频）。不带 id 取最新一条；首页「小基推荐」卡片和消息中心那条都跳这里 |
| `/api-center` | ApiCenter | `{requiresAuth:true}` | API 模型中心 |
| `/agent-center` | AgentCenter | `{requiresAuth:true}` | 智能体中心 |
| `/agent-center/:agentKey` | AgentDetail | `{requiresAuth:true}` | 智能体详情调节 |
| `/wordbook` | Wordbook | `{requiresAuth:true}` | 词条本 |
| `/open-source` | OpenSource | `{requiresAuth:false}` | 开源项目（08-22 公开） |
| `/guide` | Guide | `{requiresAuth:true}` | 使用指引 |
| `/theme` | ThemeShare | `{requiresAuth:false}` | 外观码分享直达页（免登录预览 + 一键应用） |
| `/settings` | Settings | `{requiresAuth:true}` | **统一设置中心（10 模块，含桌宠 / 快捷键）** |
| `/community` | Community (子路由) | `{requiresAuth:true}` | 社区 (8 子路由) |
| ~~`/xiaoji/settings`~~ | → **redirect 到 `/settings`** | —— | 小基设置已内嵌进设置中心（2026-09-28），保留路由只为老书签不断 |
| ~~`/xiaoji/call`~~ | → **redirect 到 `/home`** | —— | 小基 = 主界面（2026-08-25） |
| `/xiaoji/voice-call` | XiaojiVoiceCall | `{requiresAuth:true}` | 小基语音通话（独立沉浸页） |
| `/xiaoji/search` | XiaojiSearch | `{requiresAuth:true}` | 小基搜索页 |
| **学科计划 (新)** |
| `/subject-plan` | SyllabusHub | `{requiresAuth:true}` | ★ 考纲列表 |
| `/subject-plan/:syllabusId` | SyllabusDetail | `{requiresAuth:true}` | ★ 考纲详情 |
| `/subject-plan/:syllabusId/practice` | SubjectPractice | `{requiresAuth:true}` | ★ 做题页 |
| `/subject-plan/:syllabusId/exam/:paperId` | ExamPaper | `{requiresAuth:true}` | ★ 真题套卷 |
| **管理后台** |
| `/admin` | AdminLayout (子路由) | `{requiresAuth, requiresAdmin}` | 管理后台 |

### 7.2 路由守卫逻辑

`router.beforeEach()` 中的判定链（按优先级）：

```
1. 未登录 访问 requiresAuth 页面 → redirect /login?redirect=原路径
2. 非管理员 访问 requiresAdmin 页面 → redirect /home
3. 已登录 访问 /login 或 /        → redirect /onboarding (需引导) 或 /home
4. 已登录 访问 /home 且需引导      → redirect /onboarding
5. 已登录 访问 /onboarding 且无需引导且非编辑模式 → redirect /home
6. 其他情况 → 放行
```

**`needsOnboarding` 判断**：`isLoggedIn && !user.learning_stage` — 用户已登录但未设置学习阶段。

> **Flutter 迁移（2026-12-07）**：App 新增 `/onboarding` 两步引导（阶段 * / 年级 * / 专业 → 目标 / 难度 / 讲解 / 每日时长，均可跳），保存走 `PUT /auth/update-learning-info`。守卫与上表 3–5 同口径：登录后落到 `/home` 且 `learning_stage` 为空才跳引导，其他页面不强制拦。App 的「跳过，以后设置」按账号记本机 `jz_onboarding_skipped_<uid>`，下次启动不再拦（网页端跳过会被守卫送回引导页，App 未照搬这个循环）。

### 7.3 核心页面详解

#### 7.3.1 SyllabusHub（考纲列表）

**功能**：
- 17 考纲卡片网格布局
- 搜索（按名称模糊匹配）
- 筛选（按题目数量范围 / 是否有计划）
- 收藏（localStorage 持久化，key: `jizhi-fav-syllabi`）
- 每张卡片显示：缩写标 + 颜色 + 名称 + 简介 + 题目数 + 计划状态

**N+1 优化**：所有用户的计划通过一次 `In()` 查询批量获取，不做逐考纲请求。

#### 7.3.2 SyllabusDetail（考纲详情）— 5 Tab 总控台

| Tab | 内容 | 认证要求 | 计划要求 |
|-----|------|---------|----------|
| 概览 | intro + suitable_for + 维度卡片 + 真题/仿真卷按钮 + 「AI 出卷」+ 诊断/题库入口 | 否 | 否 |
| 题库 | 题目列表 + 分类筛选 + 题型筛选 + 搜索 + 收藏 + 分页 + 题目颜色状态条 | 否 | 否 |
| 每日任务 | 当天任务列表 + 已分配题目 + 做题按钮 | 是 | 是 |
| 知识点 | 掌握度列表（名称/分数/总次数/正确次数/最后练习时间） | 是 | 是 |
| 错题本 | 错题列表 + 题目详情 + 答错次数 | 是 | 是 |

**题目颜色状态条**：
```css
.red    → rate < 40%  → 薄弱 (weak)
.yellow → 40% ≤ rate < 60% → 待巩固 (consolidating)
.green  → rate ≥ 60% → 优势 (strong)
```

#### 7.3.3 SubjectPractice（做题页）

**布局切换**：
- 非编程题 → 单栏居中 (题目面板 + 选项/答案区 + 提交按钮)
- 编程题 → 左右分栏 OJ 风格
  - 左 34%：题目面板（独立滚动） + 输入输出说明 + 限制条件 + 样例
  - 右 66%：暗色终端代码编辑器 + `<details>` 折叠自定义输入 + ▶运行 + 提交

**11 种题型渲染**：
```vue
<!-- choice / choice_single → 单选按钮组 -->
<template v-if="isSingleChoice(qtype)">...</template>

<!-- choice_multi / choice_indefinite → 多选复选框 -->
<template v-else-if="isMultiChoice(qtype)">...</template>

<!-- fill → 输入框 -->
<template v-else-if="qtype === 'fill'">...</template>

<!-- cloze → 多个下拉框 -->
<template v-else-if="qtype === 'cloze'">...</template>

<!-- calculation → 数值输入框 -->
<template v-else-if="qtype === 'calculation'">...</template>

<!-- translation/essay/short_answer/... → 多行文本框 -->
<template v-else-if="isLongTextType(qtype)">...</template>

<!-- programming → 代码编辑器分栏 (特殊处理) -->
<template v-else-if="qtype === 'programming'">...</template>
```

**倒计时器**：正向计时，换题自动重置，提交停止。格式 `⏱ MM:SS`。

**编程题特性**：
- 代码编辑器：`#0a0f1a` 暗色底 + 等宽字体 + Tab 缩进 + Enter 自动缩进
- 语言选择器：`<select>` 下拉，选项从考纲 `languages` 字段取
- 语言记忆：`localStorage.setItem('code-language-{syllabusId}', lang)`
- 判题动画：逐测试点顺序揭示，AC 绿色 / WA 红色 / TLE 黄色 / RE 紫色

**Flutter 迁移（2026-12-03）**：App 做题页支持编程题——等宽代码编辑器
（Python / C / C++ / Java）、自定义输入、`POST /subject-plan/code/run`
试运行、`POST /subject-plan/code/submit` 沙箱逐点判分；结果卡显示
通过数 / 得分 / 逐点状态（AC/WA/TLE/RE）与 AI 批改，无测试用例时后端
回退 AI 批改。计划任务的编程题判分后用
`PUT /learning-plan/task/answer` 回写作答（网页端 `reportToPlan` 同口径）。

---

## 8. 数据库设计

### 8.1 ER 图（实体关系）

```
profiles (Supabase Auth)
  │
  │ 1:N
  ▼
subject_plans ──────────┬────────── plan_daily_tasks
  │ id (PK)             │             │ id (PK)
  │ user_id (FK)        │             │ plan_id (FK)
  │ syllabus_id          │             │ day_number
  │ name                 │             │ question_ids[]
  │ goal_score           │             │ completed_ids[]
  │ period_days          │             │ completed
  │ status               │             └────────────┘
  │
  ├─── diagnosis_results
  │      │ id (PK)
  │      │ plan_id (FK)
  │      │ answers (JSONB)
  │      │ accuracy
  │
  ├─── question_records
  │      │ id (PK)
  │      │ user_id (FK)
  │      │ plan_id (FK)
  │      │ question_id
  │      │ user_answer (JSONB)
  │      │ is_correct
  │      │ source
  │      │ time_spent
  │
  └─── user_kp_mastery
         │ id (PK)
         │ user_id (FK)
         │ plan_id (FK)
         │ kp_id, kp_name
         │ mastery_score
         │ correct_count, total_count

管理后台表:
  user_feedback ───────── content_reports ───────── user_qa
  system_announcements    admin_audit_logs

安全与风控表（2026-10-15）:
  security_events         攻击/风控事件流水（只记失败和拦截，队列满丢最旧）
  ai_generation_audit     AI 生成审计（成功也记）—— ⚠️ **刻意与上面那张分开**

  user_reputation ──1:N── user_reputation_logs     当前分 / 流水
  reputation_rules                                 加减分规则（改表即可，代码零改动）
  reputation_tiers                                 档位阈值（excellent/normal/restricted/high_risk）

  posts.status / comments.status                   先审后发（published/pending/rejected）
```

### 8.2 学科计划核心表 DDL

#### subject_plans
```sql
CREATE TABLE IF NOT EXISTS subject_plans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    syllabus_id TEXT,         -- ★ 关联考纲 ID (cet4, cet6, ...)
    subject TEXT NOT NULL DEFAULT 'cet4',
    name TEXT NOT NULL DEFAULT 'CET-4 备考计划',
    goal_score INTEGER NOT NULL DEFAULT 425,
    period_days INTEGER NOT NULL DEFAULT 30,
    daily_minutes INTEGER NOT NULL DEFAULT 60,
    daily_question_count INTEGER NOT NULL DEFAULT 0,
    total_days INTEGER NOT NULL DEFAULT 0,
    completed_days INTEGER NOT NULL DEFAULT 0,
    total_questions INTEGER NOT NULL DEFAULT 0,
    completed_questions INTEGER NOT NULL DEFAULT 0,
    end_date TEXT,            -- ★ 计划结束日期 (YYYY-MM-DD)
    status TEXT NOT NULL DEFAULT 'active',  -- active / paused / completed / archived
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- 索引
CREATE INDEX IF NOT EXISTS idx_subject_plans_user ON subject_plans(user_id);
CREATE INDEX IF NOT EXISTS idx_subject_plans_status ON subject_plans(status);
```

#### plan_daily_tasks
```sql
CREATE TABLE IF NOT EXISTS plan_daily_tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    plan_id UUID NOT NULL,
    user_id UUID,
    day_number INTEGER NOT NULL DEFAULT 1,
    title TEXT,               -- 任务标题 (e.g. "高频词练习")
    question_type TEXT,       -- 题型 (e.g. "choice")
    category TEXT,            -- 分类 (e.g. "vocabulary")
    question_count INTEGER DEFAULT 5,
    estimated_minutes INTEGER DEFAULT 15,
    completed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

#### diagnosis_results
```sql
CREATE TABLE IF NOT EXISTS diagnosis_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    plan_id UUID NOT NULL,
    user_id UUID NOT NULL,
    answers JSONB DEFAULT '[]',   -- 数组: [{question_id, user_answer, is_correct, ...}]
    accuracy INTEGER DEFAULT 0,
    correct_count INTEGER DEFAULT 0,
    total_count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

#### question_records

> ⚠️ **这张表近乎空的（真库 7 行）。** 真正在写「作答 + 逐题掌握度」的是
> Supabase 的 **`questions` 表**（470 行），它属于**资源库链**；本表属于
> **学科计划链**（每日任务提交）。两张表名都像"作答记录"，用错会得到
> 一个看着合理、其实毫无意义的数字 —— 主面板那张被撤掉的「总做题数」就是。

```sql
CREATE TABLE IF NOT EXISTS question_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    plan_id UUID NOT NULL,
    question_id TEXT NOT NULL,    -- 题目ID (对应 JSON 中的 id)
    task_id UUID,
    source TEXT DEFAULT 'daily',  -- daily / free / diagnosis
    user_answer TEXT,             -- 用户答案 (JSON 或 文本)
    is_correct BOOLEAN DEFAULT FALSE,
    score INTEGER DEFAULT 0,
    ai_feedback JSONB DEFAULT '{}',
    time_spent INTEGER DEFAULT 0, -- 用时(秒)
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- 索引
CREATE INDEX IF NOT EXISTS idx_question_records_user ON question_records(user_id);
CREATE INDEX IF NOT EXISTS idx_question_records_plan ON question_records(plan_id);
CREATE INDEX IF NOT EXISTS idx_question_records_correct ON question_records(is_correct);
```

#### user_kp_mastery
```sql
CREATE TABLE IF NOT EXISTS user_kp_mastery (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    plan_id UUID NOT NULL,
    kp_id TEXT NOT NULL,
    kp_name TEXT DEFAULT '',
    category TEXT DEFAULT '',
    sub_category TEXT DEFAULT '',
    mastery_score NUMERIC(5,1) DEFAULT 0,   -- ★ EWMA 分数 0-100
    correct_count INTEGER DEFAULT 0,
    total_count INTEGER DEFAULT 0,
    last_practiced_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, plan_id, kp_name)       -- ★ 每个计划每个知识点仅一行
);
```

### 8.3 管理员系统表 DDL

#### user_feedback
```sql
CREATE TABLE IF NOT EXISTS user_feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID, nickname TEXT, email TEXT,
    feedback_type TEXT,              -- bug / suggestion / other
    content TEXT NOT NULL,
    status TEXT DEFAULT 'pending',   -- pending / resolved
    admin_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);
```

#### content_reports
```sql
CREATE TABLE IF NOT EXISTS content_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    reporter_id UUID, reporter_nickname TEXT,
    target_type TEXT NOT NULL,       -- post / comment
    target_id UUID, reason TEXT,
    status TEXT DEFAULT 'pending',   -- pending / resolved / dismissed
    admin_id UUID, admin_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);
```

#### system_announcements
```sql
CREATE TABLE IF NOT EXISTS system_announcements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT NOT NULL,
    content TEXT,
    image_url TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_by UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

#### admin_audit_logs
```sql
CREATE TABLE IF NOT EXISTS admin_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    admin_id UUID NOT NULL,
    admin_nickname TEXT,
    action TEXT NOT NULL,            -- ban_user / set_admin / create_question / resolve_report / ...
    target_type TEXT,                -- user / post / question / report / feedback / ...
    target_id TEXT,
    detail JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 8.4 本地题库数据模型

题库是 **17 个独立 JSON 文件**，不在 Supabase 中。每道题目的 JSON Schema：

```json
{
  "id": "cet4-vocab-001",
  "category": "vocabulary",
  "sub_category": "高频核心词",
  "kp_id": "cet4-vocab-highfreq",
  "kp_name": "高频词辨析",
  "question_type": "choice",
  "difficulty": 2,
  "content": {
    "stem": "The company has ____ a new policy...",
    "options": ["A. adopted", "B. adapted", "C. adjusted", "D. admitted"],
    "input_description": "输入格式说明",       // 仅编程题
    "output_description": "输出格式说明",      // 仅编程题
    "constraints": "数据范围",                // 仅编程题
    "test_cases": [                           // 仅编程题
      { "input": "样例输入", "output": "样例输出", "description": "说明" }
    ]
  },
  "answer": "A",                              // choice: "A", fill: "word", programming: "参考代码"
  "explanation": "adopt 意为「采纳」...",
  "distractor_analysis": {                    // 干扰项分析 (可选)
    "B": "adapt 意为「适应」",
    "C": "adjust 意为「调整」",
    "D": "admit 意为「承认」"
  }
}
```

### 8.5 索引策略

| 表 | 索引 | 查询场景 |
|----|------|----------|
| `subject_plans` | `user_id`, `status` | 用户计划列表 |
| `plan_daily_tasks` | `plan_id` | 按计划查任务 |
| `question_records` | `user_id`, `plan_id`, `is_correct` | 已做题目/错题查询 |
| `user_kp_mastery` | `user_id`, `plan_id` | 掌握度查询 |
| `user_feedback` | `status`, `created_at DESC` | 待处理反馈排序 |
| `content_reports` | `status`, `(target_type, target_id)` | 举报查询 |
| `admin_audit_logs` | `admin_id`, `action`, `created_at DESC` | 日志查询 |

### 8.6 安全与信誉表（2026-10-15）

**四份建表脚本**（都可重复执行，幂等）：

| 脚本 | 建什么 |
|---|---|
| `sql/security_center.sql` | `security_events` + 顺手收掉 `admin_audit_logs` / `content_reports` 的 anon 权限 |
| `sql/reputation.sql` | 信誉四张表 |
| `sql/content_review_queue.sql` | `posts` / `comments` 加 `status` + 审核痕迹列 |
| `sql/ai_generation_audit.sql` | `ai_generation_audit` 生成审计表 |

| 表 | 索引 | 查询场景 |
|----|------|----------|
| `security_events` | `occurred_at DESC` · `(event_type, occurred_at DESC)` · `(user_id, …)` · `(ip, …)` · `(severity, …) WHERE severity IN ('high','critical')` | 列表默认排序 / 趋势 / 两个 Top 榜 / 只看高危 |
| `ai_generation_audit` | `created_at DESC` · `(purpose, …)` · `(user_id, …)` · `(status, …) WHERE status <> 'ok'` | 列表 / 按用途 / 按用户 / **只看失败的**（部分索引，绝大多数行是 ok，排除掉能小一个量级） |
| `user_reputation` | 主键就是 `user_id` | — |
| `user_reputation_logs` | `(user_id, created_at DESC)` · `(reason_code, …)` · `(user_id, reason_code, created_at DESC)` | 变更历史 / 哪条规则最常触发 / 幂等判重 |
| `reputation_rules` / `reputation_tiers` | 主键 `code` | 引擎每次读表（缓存 5 分钟） |

**⚠️ 建表的两个固定套路**（本项目踩过多次，每份脚本都照做）：

1. **先 `REVOKE ALL ... FROM anon, authenticated;` 再 `GRANT ... TO service_role;`** ——
   Supabase 建表时的默认权限会**把 anon / authenticated 一起授上**，光建表不加这段，
   安全事件表就是**对全网公开的攻击日志**。顺序不能反，且必须成对出现。
2. **BIGSERIAL 的序列要单独授权** —— `GRANT ON TABLE` **不覆盖序列**。
   漏了这条的表现是：service_role 能读能写，但 INSERT 报
   `42501 permission denied for sequence ...`。

**⚠️ 刻意不加 CHECK 约束的地方**：

- `ai_generation_audit.status` —— 调用点还在陆续往网关迁，新失败类型随时会出现。
  加了 CHECK 的话，一个新类型会让**整条审计写入失败**，而那是这里最不该发生的事。
  合法性在 Python 侧校验并告警。（同 `notifications` 那次教训）
- `user_reputation_logs.delta` —— **`delta = 0` 是合法且必要的一种记录**。
  0 分用户继续违规时分不动，但「今天又违规了」必须留下 ——
  自然恢复的判定是「连续 N 天没有扣分记录」，不记这条的话，
  一个在 0 分持续违规的人**恢复计时器会照常往前走**。

**⚠️ 容量**：`ai_generation_audit` 是**只增**的，而且是全站每次生成一行。
暂无保留策略 —— **故意不现在拍**（还没有真实量级数据，拍一个保留天数就是瞎猜）。
到量了再定：定时 DELETE 或按月分区后 DROP 老分区。

---

## 9. 认证与安全体系

### 9.1 认证架构

```
┌─────────────────────────────────────────────────────────┐
│                    认证入口                              │
│                                                         │
│  来源 A: 邮箱密码登录     来源 B: 小程序微信一键登录      │
│  ┌─────────────────┐   ┌──────────────────────┐        │
│  │ POST /auth/login │   │ GET /auth/wechat/     │        │
│  │ → Supabase Auth  │   │   qrcode → callback   │        │
│  │ → 返回 Supabase  │   │   → poll/login        │        │
│  │   JWT            │   │ → 自签 JWT (HS256)    │        │
│  └────────┬────────┘   └──────────┬───────────┘        │
│           │                       │                     │
│           ▼                       ▼                     │
│  ┌─────────────────────────────────────────────────┐   │
│  │            Token: Authorization Header           │   │
│  │           Authorization: Bearer <token>          │   │
│  └─────────────────────┬───────────────────────────┘   │
│                        │                                │
│                        ▼                                │
│  ┌─────────────────────────────────────────────────┐   │
│  │       auth_middleware.get_current_user()          │   │
│  │                                                   │   │
│  │  Step 1: 尝试自签 JWT 解码                        │   │
│  │    jwt.decode(token, JWT_SECRET, HS256)            │   │
│  │    → 成功: 返回 payload.sub (user_id)              │   │
│  │    → ExpiredSignatureError → HTTP 401              │   │
│  │    → InvalidTokenError → 继续 Step 2               │   │
│  │                                                   │   │
│  │  Step 2: Supabase Auth 验证                        │   │
│  │    GET https://xxx.supabase.co/auth/v1/user        │   │
│  │    Authorization: Bearer <token>                   │   │
│  │    apikey: SUPABASE_KEY                            │   │
│  │    → 200: 返回 user_id                             │   │
│  │    → 4xx/5xx: HTTP 401/503                         │   │
│  └─────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

### 9.2 JWT 双模验证流程

```python
# backend/utils/auth_middleware.py (79行)
async def get_current_user(authorization: str = Header(None)) -> str:
    # 1. 提取 token
    token = authorization.replace("Bearer ", "").strip()

    # 2. 尝试自签 JWT (微信登录 token，本地零延迟)
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
        user_id = payload.get("sub") or payload.get("user_id")
        if user_id:
            return user_id     # ← 成功，立刻返回
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token 已过期")
    except jwt.InvalidTokenError:
        pass                   # ← 不是自签 JWT，继续走 Supabase

    # 3. Supabase 验证 (邮箱登录 token，需网络请求)
    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.get(
            f"{settings.SUPABASE_URL}/auth/v1/user",
            headers={"apikey": settings.SUPABASE_KEY, "Authorization": f"Bearer {token}"}
        )
        if res.status_code != 200:
            raise HTTPException(401, "Token 无效或已过期")
        return res.json().get("id")
```

**设计优势**：
- 自签 JWT 验证在本地完成，零网络延迟，Supabase 宕机时微信用户仍可正常使用
- 优先验证自签 JWT 是因为它更快且更可靠（不依赖外部服务）
- Supabase JWT 作为补充，兼容传统的邮箱密码登录

### 9.3 三级角色鉴权

`profiles` 表的 `role` 字段（TEXT）控制权限：

| 角色 | 标识 | 权限 |
|------|------|------|
| `super_admin` | `role = 'super_admin'` | 全部权限 + 设/撤管理员 + 审计日志查看 |
| `admin` | `role = 'admin'` 或 `is_admin = TRUE` | 用户管理 + 内容审核 + 题库 CRUD + 公告 |
| `user` | `role = 'user'` 或其他 | 无后台权限 |

```python
# backend/utils/admin_middleware.py (96行)
async def get_current_admin(current_user = Depends(get_current_user)) -> str:
    """验证管理员身份"""
    # 用 service_role key 查 profiles (绕过 RLS)
    res = await client.get(
        f"{SUPABASE_URL}/rest/v1/profiles?id=eq.{current_user}&select=role,is_admin"
    )
    role = data[0].get("role", "")
    is_admin = data[0].get("is_admin", False)
    if role not in ("admin", "super_admin") and not is_admin:
        raise HTTPException(403, "无权访问管理后台")
    return current_user

async def get_current_super_admin(current_user = Depends(get_current_user)) -> str:
    """验证超级管理员身份"""
    # 同上，但要求 role == "super_admin"
```

### 9.4 微信 OAuth 接入（2026-09-28 已整节移除）

> **本节作废。** 网页端的「公众号测试号扫码登录」与「登录后绑定微信」两条链路
> 已于 2026-09-28 全部删除。原因见 5.11.0：测试号是开发调试工具不该上生产，
> 而个人主体**也做不了**网页/APP 的微信登录（要企业主体 + 300 元/年认证）。

**当前各端的登录方式**：

| 端 | 登录方式 |
|---|---|
| 网页 / 桌面 | 邮箱 + 密码、邮箱验证码 |
| 微信小程序 | `wx.login()` → `POST /auth/wx-login`，**首次自动建号**（占位邮箱 `wx_{openid}@miniapp.local`）；之后可在设置页补真实邮箱 + 密码，把这个账号「打通」到其他端 |

**为小程序仍保留的**：`profiles.wechat_openid` / `wechat_unionid` 两列
（`backend/sql/add_wechat_columns.sql`）—— 小程序的 openid 仍存在这里，**别删**。

**同时失效的**：`BACKEND_EXTERNAL_URL`（原为微信回调地址，现无消费方）、
`qrcode` + `Pillow` 依赖、后端监听 80 端口的要求。

**扫码登录没有取消，只是推迟**：用户明确——扫码那一端**只做 Flutter 手机应用**，
等它出来再做，小程序不掺和。

### 9.5 速率限制（2026-10-15 重做）

**实现**：`utils/security_middleware.py` —— **纯 ASGI 中间件**。

> ⚠️ **不用 `BaseHTTPMiddleware`**：这个应用 SSE 流式接口很多，而后者是已知会
> **干扰流式响应和 background task** 的。
> 它**只从 ASGI scope 读 header / method / path，一个字节的正文都不消费** —— 否则会和路由抢 body。

**两条闸串行都查**（IP 档 + 用户档），**不是二选一**：小的那个先咬。

| 端点前缀 | IP 限 | 用户限 | 窗口 | 用途 |
|---|---|---|---|---|
| `/questions/generate` | 120 | 20 | 60s | AI 出题 |
| `/questions/evaluate` | 120 | 20 | 60s | AI 批改 |
| `/subject-plan/code/run` | 60 | 10 | 60s | 代码沙箱执行 |
| `/subject-plan/code/submit` | 60 | 10 | 60s | 代码沙箱提交 |
| `/xiaoji/tts` · `/xiaoji/asr`（含 `/community/` 前缀） | 90 | 20 | 60s | 语音合成 / 识别 |
| `/video/generate-mine` | 30 | 5 | 60s | 触发生成视频 |
| `/auth/` | 120 | — | 60s | 认证接口 |
| **默认（兜底）** | 300 | 600 | 60s | 其余全部 |

**认证接口另有一套更细的**（`utils/rate_limit.py` 内存计数器）：

| 端点 | 限制 | 窗口 |
|---|---|---|
| `POST /auth/login` | 同一 IP+账号 5 次 | 60s |
| `POST /auth/send-code` | 同一 IP+邮箱 1 次 | 60s |
| `POST /auth/register` | 同一 IP 3 次 | 60s |

> ⚠️ **限流器是进程内内存实现**，单 worker 下有效。改成 `gunicorn -w N` /
> `uvicorn --workers N` 的话**实际额度会放大 N 倍且各 worker 互不相通**，
> 届时必须换 Redis（接口可保持不变）。**启动时会打印这条警告。**

**其余上传限制**：图片 PNG/JPEG/GIF/WebP + 5MB；头像强制 resize → 200×200 PNG。

**XSS 防护**：`SubjectPractice.vue` 用 `v-html` 渲染完形填空题干前，通过 `fillStemHtml()` 剥离 HTML 标签。

### 9.6 真实 IP（2026-10-15）

线上拓扑是 **`客户端 → Nginx → 127.0.0.1:8000`**，所以 `request.client.host` **恒为 127.0.0.1**。

> ⚠️ **2026-09-27 踩过一次**：wx-bind 限流变成**全校一个桶**。当时只把 key 改成「IP+账号」
> **绕过去了、根因没动**。这次补 `utils/client_ip.py` 正面解决。

🎯 **判据是 `is_via_trusted_proxy()`，不是「peer != ip」**：

| 场景 | peer | get_client_ip() | 相等？ |
|---|---|---|---|
| 直连（绕过 Nginx） | 真实地址 | **同一个真实地址** | **相等** |
| 经代理（正常） | 127.0.0.1 | 真实地址 | 不等 |

**方向正好相反** —— 写反了会让每条正常请求都被塞一个 `peer_ip: 127.0.0.1` 的噪音字段。

### 9.7 安全事件（2026-10-15）

`security_events` 表（`sql/security_center.sql`）+ `utils/security_log.py`。**三条硬约定**：

1. **不阻塞请求** —— 内存队列 + 后台消费者
2. **不静默失败** —— 丢弃和写失败都计数上报
3. **不无限增长** —— 队列有上限，满了**丢最旧的**（新事件更可能对应正在发生的攻击）

> ⚠️ **第 3 条决定了它不能兼职做生成审计**：全量生成灌进去，等于**让 AI 用量把真正的攻击记录挤掉**。
> 生成审计走另一张表，见 9.10。

**事件类型**（`组.动作`，与 `utils/security_log.py` 的常量逐条对齐）：

`auth.login_failed` · `auth.login_throttled` · `auth.token_invalid` · `auth.banned_access` ·
`auth.register_throttled` · `auth.sendcode_throttled` · `rate_limit.hit` · `access.forbidden` ·
`access.impersonation` · `access.pii_probe` · `content.banned_word` · `content.blocked` ·
`reputation.changed` · `reputation.blocked` · `suspicious.generic`

**严重级**：`critical`（需立刻处理）/ `high`（高危）/ `warn`（可疑）/ `info`（记录）。

> ⚠️ **图标和中文标签是硬性配套，颜色只是辅助。**
> `high` / `warn` 在浅色卡片底上只有 **2.55:1 / 1.77:1**，**低于 3:1** ——
> 这不是配色失误，状态色板就是这么定的。所以颜色在这儿**绝不能单独承载含义**。

### 9.8 信誉值（2026-10-15）

**可增可减的风控分**（0-100，默认满分）。
与 `user_stats.points` 那个**只增不减**的成长分是两回事 —— **别混**。

**四张表**（`sql/reputation.sql`）：`user_reputation`（当前分）/ `user_reputation_logs`（流水）/
`reputation_rules`（加减分规则）/ `reputation_tiers`（档位）。
引擎 `utils/reputation.py`。**四条硬约定**：

1. **任何改分都必须写流水** —— 流水是申诉的唯一依据。只存 `delta` 不存 `score_after` 的话，
   事后要靠累加还原，**漏一条就永远对不上**
2. **并发下不能读-改-写** —— 用 CAS（`PATCH ...&score=eq.<旧值>`），匹配不到就重读重试
   （不引 Postgres 函数是因为那要再跑一次 DDL）
3. **读失败一律 fail-open（当满分）** —— 信誉服务挂了不该让全站用户发不出内容。
   少拦几个帖子的代价，远小于「所有人都以为自己被封了」
4. **规则和阈值全部读表，代码里一个数字都不写死**

| 档位 | 分数 | AI 配额 | 先审后发 | 可发布 |
|---|---|---|---|---|
| `excellent` | 90-100 | 不限 | 否 | 是 |
| `normal` | 70-89 | 100/天 | 否 | 是 |
| `restricted` | 40-69 | 10/天 | **是** ⚠️ | 是 |
| `high_risk` | 0-39 | 0 | 是 ⚠️ | **否** |

> ### ⚠️ 当前状态（2026-10-17）：`content_needs_review` 已在生产库改为 `false`
>
> **`restricted` / `high_risk` 两档的「先审后发」当前不生效。** 上表标 ⚠️ 的两格是
> **功能设计**，不是当前线上行为。
>
> **为什么关**：后台审核页面尚未开发（全前端搜 `content-review` 零命中，
> 只有视频审核页 `AdminVideos.vue`，那是另一套）。开着的话，信誉分掉到 69 以下的用户
> 新发的内容会以 `status='pending'` 落库、**只有他自己看得到，而管理员没有界面能放行**；
> 前端还会照样弹「发布成功」（`CommunityFeed.vue:230` 写死），驳回通知也发不出去
> （`system.content_rejected` 没在 `notification_registry` 登记）。
>
> **怎么关的**（不用重打包 —— 档位是库里的数据，`needs_review()` → `get_tier()` →
> `load_rules()` 读的就是 `reputation_tiers` 表）：
>
> ```sql
> UPDATE public.reputation_tiers SET content_needs_review = FALSE
> WHERE code IN ('restricted', 'high_risk');
> ```
>
> ⚠️ `load_rules()` 有 **5 分钟缓存**（`_RULES_TTL = 300.0`），全项目无任何地方调
> `load_rules(force=True)` —— 改完最多 5 分钟生效，重启后端则立即生效。
>
> **`can_publish` 故意没动**：`high_risk` 发内容会当场收到 403，而那条文案本身就把
> 分数、档位、恢复办法说清楚了（`reputation_gate.py:154-159`），属于「明确拒绝」而非「卡住」。
>
> **恢复步骤**：补上 `AdminContentReview.vue`（API 早就有：`/admin/content-review/pending`、
> `/stats`、`POST /{kind}/{id}`）→ 把上面两句改成 `TRUE` → **并把 `restricted` 的
> `perks_text` 改回**「AI 生成每天限 10 次 · 新发内容需先经过审核」。
> 脚本见 `_devtools/pause-content-review.sql`。

**恢复是一条加速曲线**（不是固定值，四档全在 `reputation_rules` 里）：

| 连续清白 | 每日恢复 |
|---|---|
| < 3 天 | 0（冷却） |
| 3-6 天 | +1 |
| 7-13 天 | +2 |
| 14-29 天 | +3 |
| ≥ 30 天 | +5 |

从 0 回满分约 **38 天**；轻度过失（-3）**6 天**回满；封禁（-40）要一个多月。

> **为什么不是固定值**：第一版是 +2 / 连续 7 天，算下来从 0 回满分要 **350 天** ——
> 那不叫恢复，叫永久留疤，**而误判一定会发生**。

**三条守住的规则，每条都有测试**：只发**最高一档**（不是 1+2+3+5 全领）、
**恢复记录不能重置自己的计时器**（否则自锁）、扫描**一天只跑一次**。

**AI 配额的记账口径**：⚠️ 配额为「不限」（-1）时**不记账也不查询** —— 那是绝大多数用户，
为了给少数人限流而给所有人加两次数据库往返不划算。**代价：这些用户的 AI 使用量没有留档**
（要审计生成行为，那是网关的活，见 9.10，不该靠这张表兼职）。

### 9.9 内容可见性与先审后发（2026-10-15）

> ⚠️ **本节描述的开关当前是关闭的**（2026-10-17 起，生产库 `content_needs_review = false`）——
> 低信誉用户的内容**不会**进待审队列，`status` 一律按 `published` 落库。
> 原因与恢复步骤见上方档位表后的状态标注。下方描述的是**功能设计**。

`sql/content_review_queue.sql` 给 `posts` / `comments` 加：

- `status` TEXT NOT NULL DEFAULT `'published'`（取值 `published` / `pending` / `rejected`）
- `reviewed_by` / `reviewed_at` / `review_note`

> 用 `NOT NULL DEFAULT 'published'` 一次写完，而不是「先加可空列 → 回填 → 再 SET NOT NULL」三步 ——
> PostgreSQL 11 起带默认值的 ADD COLUMN 不重写表。

动态流的两条过滤**缺一不可**（`is_deleted=eq.false` + `or=(status.eq.published,user_id.eq.<自己>)`），
理由见 WORKFLOW_STANDARD §10.2。

### 9.10 安全包网关与生成审计（2026-10-15）

**网关**（`utils/safety_gateway.py` + `utils/ai_json.py`）是**所有 AI 生成的统一入口**：

```
准入（信誉够吗 / 今天配额够吗）
  → 入闸（用户可控的文本过违禁词，命中就拒绝生成）
  → 生成（统一走客户端、统一超时）
  → 出闸（结构 / 长度校验 + 可选的违禁词复查）
  → 记录（失败与拦截必留痕）
```

**为什么需要它**：在这之前全仓 40 处 AI 调用各写各的 —— 自己拼 messages、自己挑模型、
自己判返回值、自己抠 JSON、自己决定重试。于是同一个问题有 40 个不同的答案，
**没有一个地方能回答「我们的 AI 生成到底跑成什么样」**。

**三个刻意的取舍**：

1. **入闸只查「用户可控的那段文本」，不查整个 prompt。**
   system prompt 是我们自己写的，里面有「政治敏感」这种字眼很正常。不做这个区分，
   网关会天天误报，然后在 40 个调用处被加各种绕过 —— **那还不如没有**。
   调用方用 `input_texts={字段名: 文本}` 显式声明哪几段是用户给的。
2. **失败抛 `GatewayError`，不返回 `None`。** 返回 None 会让调用方写出
   `if result is None: 用默认值`，于是「模型挂了」和「模型答了个空」在业务层长得一模一样。
3. **不是每次生成都写安全事件** —— 理由见 9.7 的第 3 条。

**生成审计**（`sql/ai_generation_audit.sql` + `utils/gen_audit.py`）：每次生成写一行，**成功也写**。

> ⚠️ **这里刻意用「直接 await」而不是 `security_log` 那套队列**，三个理由：
> ① 调用频率差着量级（中间件每个 HTTP 请求 vs 每次生成，而生成本身要等模型几秒）；
> ② **排队会丢数据，而审计最怕丢**（丢的就是「这段用量没了」，统计失真比没有更难查）；
> ③ 调用方本来就在等。
> 详细取舍见 `utils/gen_audit.py` 的文件头。

**status 取值**（代码与库两边必须一致；表上**刻意不加 CHECK 约束** ——
新失败类型随时会出现，而约束会让**整条审计写入**失败）：

| status | 含义 | 记 latency？ |
|---|---|---|
| `ok` | 正常返回 | ✅ |
| `blocked_input` | 入闸拦下（命中违禁词） | ❌ 没调模型 |
| `quota_denied` | 信誉配额用尽 | ❌ |
| `provider_error` | 模型调用失败 | ✅ |
| `empty_output` | 模型返回空白 | ✅ |
| `too_short` | 出闸长度不足 | ✅ |
| `json_parse_failed` | 要求 JSON 但抠不出来 | ✅ |

⚠️ **两件事别混**（2026-10-16 起分得很清楚）：

| | 网关迁移 | 埋点覆盖 |
|---|---|---|
| 管什么 | 配额校验 + 违禁词入闸 + 出入闸长度 | **只管计数** |
| 现状 | **2/40** 个调用点 | **7/7 入口**（全覆盖） |
| 位置 | `safety_gateway.generate()` | 客户端层，见 9.11 |

所以「生成审计页的数字」现在已经可信（每一条都真的记了），
欠的是**安全那半边** —— 没迁网关的那些调用照常计数，但没有内容检查。

---

### 9.11 AI 调用埋点：为什么打在客户端层（2026-10-16）

**结论：埋点打在 `agents/` 的 7 个客户端函数上，不是逐个改 40 处调用点。**

```python
# agents/llm_client.py   —— 4 个
call_llm / call_llm_stream / call_llm_vision / call_llm_vision_stream
# agents/qwen_client.py  —— 3 个
call_qwen / call_qwen_stream / call_qwen_vision
```

> **真正的咽喉只有这几个。** 全站 40 处「调用点」全都是它们的**使用者**。
> 改 7 个函数 = 覆盖全站，**而且以后新写的调用点自动被计入**。
> 逐个改调用点那种做法，漏一个就是一个统计黑洞，且**没人会发现**
> —— 数字看起来永远是对的。

**为什么不走网关就够了**：网关要求调用方显式传 `purpose`，40 处都得改；
而客户端层对调用方是**透明**的。

**不走 openai SDK 的三处另接**（websocket / 私有协议，客户端层够不着）：

| 入口 | 位置 | 备注 |
|---|---|---|
| 讯飞 ASR | `utils/xunfei_client.py` 的 `speech_to_text` | 三个端点共用；⚠️ 它挂着 `ai_quota_gate("asr")`，**一直在扣用户配额** |
| 千问 TTS | `utils/qwen_tts_client.py` 的 `get_tts_audio` | 不只是语音播报，**`services/video_gen.py` 的视频配音**也走它 |
| 千问 realtime 通话 | `routers/xiaoji.py` 的 `/call-ws` | 一次通话记一行，`latency_ms` 记的是**通话时长**（不是单次请求耗时） |

登记表在 `utils/gen_audit.py` 的 `AI_ENTRY_POINTS` + `entry_point_coverage()`，
后台主面板的「已接入生成点」卡读的就是它。

**三个关键机制：**

1. **`record_soon()` —— 同步入口。** 客户端是同步的（openai SDK 的同步客户端），
   而且常跑在 `asyncio.to_thread` 的工作线程里（**那里没有事件循环**）。
   有 loop 时 `create_task`（并**自己留强引用** —— 事件循环不持有 task 的强引用，
   不存的话它可能在跑之前被 GC 掉，表现为「日志里只有一句 Task was destroyed
   but it is pending」而审计**静默少一条**）；没有 loop 时 `asyncio.run` 兜底。

2. **`handled_by_caller()` —— 防重复记账。** 网关自己会写一条**更完整的**审计
   （它知道 `purpose` / `user_id` / `input_chars`），所以走网关的调用必须让客户端层闭嘴，
   否则同一次生成记两行、**调用次数直接翻倍**，而且翻得毫无规律（取决于这次走没走网关）。
   用 **contextvar** 而不是传参：`asyncio.to_thread` 会复制上下文，协程里 set、
   工作线程里 get 能对上。

3. **`called` 标志 —— 参数问题不算调用。** 「旁白为空」「websocket-client 没装」
   这类提前返回**根本没碰到云端**，记进去就是把调用次数灌水。
   判断标准是「**云端有没有真的在为我们花钱**」，不是「代码里有没有个函数」。

**流式还要处理消费方中途断开**（`GeneratorExit`）：用户切页面时模型那边
**已经烧过 token**，不记会让统计系统性偏低 —— 记一条 `ok` 并标 `detail.aborted`。

**量纲不混**：TTS 的输入是文本（进 `input_chars`），产出是音频（字节数放 `detail`）。
把字节数塞进 `output_chars` 会让「输出长度」这个指标失去意义。

---

### 9.12 搜索词编码：`ilike_term` 与 `ilike_term_params` 的分工

`services/supabase.py` 里这两个函数**必须分清**，混用会静默搜不到：

| 函数 | 给谁用 | 行为 |
|---|---|---|
| `ilike_term()` | **手工拼 URL** 的调用方（`db.select` 的 `or_`、`url += f"&col=ilike.*{...}*"`） | 替换 `,()` 为空格 **+ `quote()` 预编码** |
| `ilike_term_params()` | **走 httpx `params=`** 的调用方 | 只替换 `,()`，**编码交给 httpx** |

> ⚠️ 2026-10-16 实测踩到：把 `ilike_term()` 的输出丢进 `params=` 会被 httpx **再编一次**
> （`%` → `%25`），中文成了 `%25E6%25B5%258B...`，服务端拿编码残渣去 LIKE ——
> **HTTP 200 但命中 0**，不报错、不抛异常。真库实测：搜「测试」命中 0。
>
> `,()` 则**两条路都必须换掉**：PostgREST 先解码整个 `or` 值再按这些字符切分，
> 所以 `%2C` 解出来照样是分隔符。实测 `,` 不换直接 `PGRST100` 400；
> `(` `)` 更阴 —— 不报错，静默 0 命中。

---

## 10. AI 集成

### 10.1 LLM 客户端

`backend/agents/llm_client.py` —— **这是全站 DeepSeek 调用的咽喉**
（埋点就打在这一层，见 9.11）：

```python
_PROVIDER = "deepseek"

def call_llm(messages, temperature=0.7, use_cache=True, purpose="unknown") -> str:
    """purpose：进生成审计的「按用途」分组。默认 unknown ——
    调用方顺手传一个（如 "question_gen"）就能让后台分得清是哪类生成。"""
    started = time.perf_counter()
    try:
        client = OpenAI(
            api_key=get_api_key(),
            base_url=get_base_url(),
            timeout=60.0          # ← 客户端级别超时
        )
        response = client.chat.completions.create(
            model=get_model(),          # deepseek-flash（V4.1 Flash）
            messages=messages,
            temperature=temperature,
            stream=False,
            timeout=55.0,          # ← 请求级别超时
            max_tokens=8192,
            **_thinking_kwargs(),  # 思考模式默认关（见下）
        )
    except Exception as e:
        gen_audit.note_fail(provider=_PROVIDER, model=get_model(),
                            purpose=purpose, started=started, error=e)
        raise                      # ← 记账后**照常上抛**，埋点不改调用方行为
    content = response.choices[0].message.content
    gen_audit.note_ok(provider=_PROVIDER, model=get_model(), purpose=purpose,
                      started=started, output=content)
    return content

def call_llm_stream(messages, temperature=0.7, purpose="unknown"):
    """流式调用，用于 AI 对话"""
    started = time.perf_counter()
    buf = []
    try:
        # 同上，但 stream=True
        for chunk in response:
            # ⚠️ 不能直接 chunk.choices[0] —— 部分模型会在流末尾补一个
            #    choices 为空的 usage 块，取 [0] 当场 IndexError 把整条流打断
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta and delta.content:
                buf.append(delta.content)
                yield delta.content
    except GeneratorExit:
        # 消费方提前断开：模型那边**已经烧过 token**，不记会让统计系统性偏低
        gen_audit.note_ok(..., output="".join(buf), detail={"aborted": True})
        raise
    except Exception as e:
        gen_audit.note_fail(..., error=e)
        raise
    gen_audit.note_ok(..., output="".join(buf))
```

**思考模式**（`_thinking_kwargs`）：DeepSeek V4.1 Flash 默认开思考，
实测首字 0.6s → 1~13s、输出 token 翻数倍且**思考计入 `max_tokens`**。
本平台默认关闭（`extra_body={"thinking": {"type": "disabled"}}`），
置 env `DEEPSEEK_THINKING=1` 可开 —— 但前端还需支持展示 `reasoning_content`。

**超时策略**：
- 客户端超时 (60s)：如果 DeepSeek 完全无响应
- 请求超时 (55s)：如果请求建立了连接但耗时过长
- 双超时保证任何 AI 请求不会永久挂起

### 10.2 AI 批改引擎

主观题批改流程（`subject_plan.py` `submit_answer()`）：

```python
# AI 批改题型列表
AI_JUDGE_TYPES = {
    "translation", "essay", "short_answer",
    "case_analysis", "teaching_design",
    "programming", "calculation", "analysis"
}

# 批改 Prompt：按题型给「批改重点 + 专属结构化字段」（EVAL_SPECS）
# 2026-09-11 之前是所有题型共用一段 detailed_analysis 自由文本，
# 模型返回什么全看运气，前端也没法按题型展示。
prompt = f"""批改以下{type_label}题：
题目: {stem}
参考答案: {ref}
学生答案: {user_answer}

输出 JSON（字段随题型而定）：
{{"score": 0-100, "is_pass": true/false,
  "feedback": "简短批改意见（50字内）",
  ...该题型的专属字段}}
"""

# 使用 low temperature 保证一致性
fb = call_llm([...], temperature=0.3)  # ← 0.3: 减少随机性，评分更稳定
```

**各题型的专属结构化字段**：

| 题型 | 专属字段 | 说明 |
|------|---------|------|
| 选择题 | `option_analysis` | A/B/C/D **逐项**对错与理由 |
| 计算题 | `steps` | 分步对错，能定位到哪一步错的 |
| 简答题 | `key_points` | 得分点逐个命中情况 |
| 编程题 | —— | **有测试用例时已由沙箱判分，明确要求 AI 不要推翻判分结果** |

**JSON 容错**：
```python
m = re.search(r'\{[\s\S]*\}', fb)       # 从 AI 回复中提取 JSON 块
if m:
    ai_feedback = json.loads(m.group())
```

### 10.3 AI 学习规划生成

```python
# temperature=0.7: 有一定随机性但结构可控
plan_prompt = f"""
你是学习规划专家。根据诊断结果生成备考计划：
- 考纲名称/维度/可用题型
- 目标分数/学习天数/每日分钟
- 诊断正确率 + 逐题详情

返回 JSON 格式：
{{
  "plan_name": "xxx",
  "daily_tasks": [
    {{"day_number": 1, "tasks": [
      {{"title": "...", "type": "choice", "category": "vocabulary",
        "question_count": 5, "minutes": 15}}
    ]}}
  ]
}}
"""
ai_resp = call_llm([...], temperature=0.7)

# JSON 提取 + 解析
json_match = re.search(r'\{[\s\S]*\}', ai_resp)
plan_data = json.loads(json_match.group())

# Fallback: AI 失败时用默认计划
if not plan_data:
    plan_data = { "plan_name": f"{考纲名} 备考计划", "daily_tasks": [...] }
```

### 10.4 题库批量生成

`backend/scripts/seed_all_banks.py` 的生成策略：

```
输入: syllabi.json (17 考纲 × 目标题量)
      已有题库文件 (*.json)

算法:
  for each syllabus:
      current = len(load_questions(bank_file))
      needed = target_count - current
      per_dim = needed / len(dimensions) + 5

      for each dimension:
          for each batch (BATCH_SIZE=6):
              1. 轮换子分类和题型 (dim_done % len(subs/types) 取模)
              2. build_prompt() → 构造题型特定的 prompt
              3. call_llm(t=0.7) → 获取 AI 响应
              4. 括号计数法提取 JSON 数组 (处理嵌套 [])
              5. 剥离 markdown 代码块 (```json ... ```)
              6. 修复尾逗号、截断
              7. 逐字符回退修复
              8. 类型过滤 (只保留 dict 条目)
              9. 补充 category/sub_category/kp_name/question_type
              10. save_questions() → 去重 → 写入 JSON
              sleep(1.5s)
```

**JSON 提取容错链**：正则初步匹配 → 括号计数 → 代码块剥离 → 尾逗号修复 → 逐字符回退 → 类型过滤。每道题都保证有 `id` (UUID)、`category`、`sub_category`、`question_type` 等必要字段。

---

## 11. 代码判题沙箱

### 11.1 沙箱架构

```
POST /subject-plan/code/submit
  │
  ├── 1. 取题：本地题库优先 (bank_get_by_ids)
  │     → 找不到则**回落到 Supabase `questions` 表**（AI 生成的题走这条）
  │     → content.test_cases[] 或 content 文本中的 ---TEST_CASES--- 块
  │     题型闸接受 `programming` 与 `coding` 两种写法
  │
  ├── 2a. 有测试用例 → 沙箱执行模式
  │     │
  │     │   for each test_case:
  │     │       ├─ Python → _run_python_local()
  │     │       │   subprocess.run([sys.executable, tmp.py],
  │     │       │                  input=stdin, timeout=5s)
  │     │       │
  │     │       ├─ C/C++ → _run_compiled_local()
  │     │       │   gcc/g++ src.c -o exe → ./exe < stdin
  │     │       │
  │     │       ├─ Java → _run_compiled_local()
  │     │       │   javac -encoding UTF-8 Main.java → java Main < stdin
  │     │       │   （-encoding 不能省：源码按 UTF-8 落盘而 javac 跟随平台
  │     │       │    编码，中文 Windows 是 GBK，含中文的代码必然编译失败）
  │     │       │
  │     │       └─ 无编译器 → 回退 AI 批改
  │     │
  │     │   执行完毕后:
  │     │       judge_test_case(stdout, expected) → AC/WA
  │     │       检查 exit_code → RE
  │     │       检查 timeout → TLE
  │     │
  │     └── 返回测试结果数组 + 总分
  │
  └── 2b. 无测试用例 → AI 批改降级模式
        call_llm(programming judge prompt, t=0.3)
        → { score, is_pass, feedback }
```

### 11.2 编译器发现与配置

```python
# compiler 发现优先级
def _find_compiler(names: list[str]) -> str | None:
    # 1. 内置路径 (utils/mingw/bin/)
    for base in [_MINGW_BIN, _JDK_BIN]:
        for name in names:
            if (base / f"{name}.exe").exists():
                return str(base / f"{name}.exe")

    # 2. winget 安装路径
    #    ~/AppData/Local/Microsoft/WinGet/Packages/*WinLibs*/mingw64/bin/
    if _WINGET_MINGW_BIN:
        for name in names:
            if (_WINGET_MINGW_BIN / f"{name}.exe").exists():
                return str(_WINGET_MINGW_BIN / f"{name}.exe")

    # 3. 系统 PATH
    import shutil
    for name in names:
        found = shutil.which(name)
        if found: return found

    return None
```

**编译器安装** (Windows)：
```powershell
# MinGW GCC/G++ (C/C++ 判题)
winget install WinLibs.MinGW-w64
```

**Java（JDK 17）——不要用 winget 装。**

2026-09-11 实测：`winget install Microsoft.OpenJDK.17` 在**非交互会话里是"假成功"**——
MSI 请求管理员提权但 UAC 弹不出来，安装器根本没执行（MSI 日志没生成、注册表/磁盘/`winget list`
三处查无此物），winget 却回报"已成功安装"。

实际方案是**免管理员的 zip 解压到仓库内预留路径**：

```
backend/utils/jdk/          # OpenJDK 17.0.20.1 LTS，已进 .gitignore
```

`code_runner.py` 通过 `_JDK_BIN = _UTILS_DIR / "jdk" / "bin"` 直接找它，无需装到系统、无需配 PATH。

### 11.3 测试点评分系统

```python
def judge_test_case(stdout: str, expected: str) -> bool:
    # 策略 1: 逐行精确匹配 (去首尾空白)
    out_lines = stdout.strip().splitlines()
    exp_lines = expected.strip().splitlines()
    if len(out_lines) == len(exp_lines):
        for a, b in zip(out_lines, exp_lines):
            if a.strip() == b.strip(): continue
            try:  # 浮点数容差
                if abs(float(a.strip()) - float(b.strip())) < 1e-6:
                    continue
            except (ValueError, TypeError): pass
            return False
        return True

    # 策略 2: 单行匹配 (忽略空格差异)
    out_flat = stdout.strip().replace(" ", "").replace("\n", "")
    exp_flat = expected.strip().replace(" ", "").replace("\n", "")
    return out_flat == exp_flat
```

**测试点结果状态**：
```python
if result.get("timeout"):
    status = "TLE"                    # Time Limit Exceeded – 黄色
elif result.get("exit_code", 0) != 0:
    status = "RE"                     # Runtime Error – 紫色
elif judge_test_case(stdout, expected):
    status = "AC"                     # Accepted – 绿色
else:
    status = "WA"                     # Wrong Answer – 红色
```

### 11.4 安全边界与限制

- 代码写入**临时文件** → subprocess 执行 → 执行后**立刻删除**临时文件
- 默认执行超时 **5 秒**，测试点可自定义 `timeout_ms`
- 无持久化进程，无网络访问权限（subprocess 默认不继承网络 socket）
- 编译错误直接返回 `stderr`，不影响沙箱进程
- **仅 Linux/macOS 上 Piston 有真正隔离**；本地 subprocess 依赖于操作系统级别的进程隔离

---

## 12. 管理后台

### 12.1 功能全景

| 页面 | 路由 | 组件 | 核心功能 | 权限 |
|------|------|------|----------|------|
| 仪表盘 | `/admin` | AdminDashboard | 统计卡片 + 快捷入口 | admin+ |
| 用户管理 | `/admin/users` | AdminUsers | 列表搜索/封禁/设管理员（超管）/用户详情 | admin+ |
| 举报·反馈·Q&A | `/admin/{reports,feedback,qa}` | AdminReports | **三个路径共用一个组件**（页内三 Tab）—— 路径分开是为了侧边栏点哪个地址就变哪个 | admin+ |
| 题库管理 | `/admin/questions` | AdminQuestions | 题目 CRUD + 筛选 + 批量导入 | admin+ |
| 公告管理 | `/admin/announcements` | AdminAnnouncements | 公告 CRUD + 图片上传。⚠️ **广播失败不回滚公告** | admin+ |
| 视频库管理 | `/admin/videos` | AdminVideos | 审核用户发布申请 / 处理举报 / 批量暖库 | admin+ |
| 操作日志 | `/admin/logs` | AdminLogs | 审计日志查询 | admin+ |
| 设置 | `/admin/settings` | AdminSettings | 全局设置 | admin+ |
| **安全中心** | `/admin/security` | AdminSecurity | **四个 Tab，见 12.4** | admin+ |

### 12.2 安全中心（2026-10-15 新增）

**四个 Tab，各自问一个不同的问题**：

| Tab | 问的问题 | 数据源 | 后端 |
|---|---|---|---|
| **总览** | 谁在打我们？ | `security_events` | 聚合：趋势 / 严重级分布 / Top IP / Top 用户 |
| **安全事件** | 具体哪一条？ | 同上 | 筛选（类型/严重级/IP/用户/端点/时间）+ 分页 |
| **用户信誉** | 这个人可信吗？ | 信誉四表 | 查分 → 变更历史 → 手动改分（**理由必填**）/ 按档位筛 |
| **生成审计** | 我们的 AI 跑成什么样？ | `ai_generation_audit` | 成功率 / 按用途 / 按模型 / 耗时 / 明细 |

**接口**（前缀 `/admin/security`）：

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/filters` | 事件类型 / 严重级清单（**来自代码登记表，不是查库 distinct** —— 后者冷启动时是空的，筛选器就是死的） |
| GET | `/events` | 安全事件分页 |
| GET | `/overview` | 安全事件总览聚合 |
| GET | `/users/{user_id}/reputation` | 某用户信誉分 + 档位 + 清白天数 + 完整变更历史 |
| PUT | `/users/{user_id}/reputation` | 手动设分（**理由必填**，空理由 422；并发冲突 409） |
| GET | `/reputation/list` | 信誉列表。2026-10-16 起**以 `profiles` 全表为准左连接**（`?search=` 按昵称/邮箱/账号搜，`?tier=` 按档位筛）—— 详见下面第 2 条 |
| GET | `/reputation/rules` | 规则 + 档位配置（只读） |
| GET | `/gen-audit/overview` | 生成审计总览（含**覆盖率**字段） |
| GET | `/gen-audit` | 生成审计明细 |

**四条使用时要记住的**：

1. **「安全事件」只记失败和拦截，不记全量生成** —— 它的队列满了会丢最旧的，
   全量灌进去等于让 AI 用量把攻击记录挤掉。要看全量生成去「生成审计」。
2. **「用户信誉」列表现在是全站用户**（2026-10-16 改）。以前只列 `user_reputation`
   里有行的人 —— 而那张表是**懒创建**的（满分继续加分时 `apply_delta` 直接 return，
   走不到 `_ensure_row`），于是 23 个用户只显示 1 个、还是个满分的。
   现在**没行 = 从未变动 = 满分**（与 `get_score()` 同口径），响应多带两个字段：
   `with_record`（其中真被动过的人数）与 `truncated`（取数触顶时如实标出来）。
   建议前端把「全站 N 人 / 其中 M 人被动过」分开说 —— 否则 23 个满分会被读成 23 条真实记录。
3. **⚠️「埋点覆盖」与「网关迁移」是两个数，别混**：埋点 **7/7 入口全覆盖**
   （打在客户端层，见 9.11）—— 所以生成审计页的**总数与成功率是可信的**；
   网关迁移仍是 **2/40** —— 没迁的那些照常计数，但**没有配额校验与违禁词入闸**。
   欠的是安全那半边，不是计数。
3. **⚠️ 读接口非 200 一律报 502，绝不降级成空列表**（`_fail`）。
   安全中心显示「没有攻击」是最危险的一种假象 —— 而「表没建 / GRANT 没给 / 网络挂了」
   全都会表现成「暂无数据」。报错文案会**指向对应的那份 SQL**
   （三块共用一个模块，写死文件名会把运维引到一份不含该表的脚本上）。

### 12.3 审计日志系统

每次管理员操作自动调用 `write_audit_log()`：

```python
async def write_audit_log(admin_id, action, target_type, target_id, detail):
    """非阻塞写入审计日志（失败不影响主流程）"""
    try:
        # 获取管理员昵称
        nick = await client.get(f"/profiles?id=eq.{admin_id}&select=nickname")

        # 写入日志
        await client.post("/admin_audit_logs", json={
            "admin_id": admin_id,
            "admin_nickname": nick,
            "action": action,           # e.g. "ban_user", "delete_question"
            "target_type": target_type, # e.g. "user", "question"
            "target_id": target_id,
            "detail": detail or {}
        })
    except Exception:
        pass  # ← 日志写入失败不抛异常
```

### 12.4 题库管理 CRUD

所有题库操作通过 `local_question_bank` 模块：

```
新增题目: POST /admin/questions?syllabus_id=cet4
  → add_questions(sid, [new_q])      # 追加到内存 + 持久化 JSON

更新题目: PUT /admin/questions/{id}
  → find_question_global(id)         # 跨考纲查找
  → q.update(update_data)            # 更新内存对象
  → save_bank_to_file(sid)           # 写回 JSON 文件

删除题目: DELETE /admin/questions/{id}
  → delete_question_global(id)       # 从内存列表 + index 移除
  → save_bank_to_file(sid)           # 写回 JSON 文件

批量导入: POST /admin/questions/import?syllabus_id=cet4
  → add_questions(sid, [...])        # 去重 + 追加 + 持久化
```

所有 CRUD 操作触发审计日志写入。

---

## 13. 本地题库引擎

### 13.1 设计动机

原系统题库存储在 Supabase 中，每次查询都需要 HTTP 请求往返：

```
旧方案: 前端 → 后端 → Supabase HTTP GET → 返回 → 筛选
         110 题 3 次往返，每次 ~200ms → 共 ~600ms

新方案: 前端 → 后端 → 内存 dict[key]  O(1) 查找
         110 题 1 次内存查找 < 1ms
```

### 13.2 数据加载流程

```python
# backend/local_question_bank.py
DATA_DIR = Path(__file__).parent / "data"
_banks: dict[str, dict] = {}  # syllabus_id → {questions: [...], index: {id: q}}

def load():
    syllabi = json.load(open(DATA_DIR / "syllabi.json"))

    for s in syllabi:
        bank_file = s.get("question_bank")
        if not bank_file: continue

        questions = json.load(open(DATA_DIR / bank_file))
        _banks[s["id"]] = {
            "questions": questions,          # list[dict] — 用于筛选/搜索
            "index": {q["id"]: q for q in questions}  # dict — O(1) 精确查找
        }

    total = sum(len(b["questions"]) for b in _banks.values())
    print(f"[题库] 总计 {len(_banks)} 个考纲题库，{total} 道题目")

# 模块导入时自动加载
load()
```

**内存占用估算**：
- 17 个 JSON 文件合计 ~21MB
- Python 内存 dict/list 开销 ~2-3x → 总内存约 50-60MB
- 远低于现代服务器的可用内存

### 13.3 查询与筛选机制

```python
def query(syllabus_id, category=None, sub_category=None,
          question_type=None, difficulty=None, search=None,
          limit=20, offset=0, random_order=False,
          exclude_ids=None) -> tuple[list[dict], int]:

    bank = _banks.get(syllabus_id)
    results = bank["questions"]  # 起始：全部题目

    # 逐步过滤（Python 列表推导式，O(n) 但 n 最大仅 1769）
    if category:      results = [q for q in results if q.get("category") == category]
    if sub_category:  results = [q for q in results if q.get("sub_category") == sub_category]
    if question_type: results = [q for q in results if q.get("question_type") == question_type]
    if difficulty:    results = [q for q in results if q.get("difficulty") == difficulty]
    if exclude_ids:   results = [q for q in results if q.get("id") not in exclude_ids]
    if search:
        kw = search.lower()
        results = [q for q in results
                   if kw in _get_stem(q) or kw in (q.get("kp_name") or "").lower()]

    total = len(results)

    if random_order: random.shuffle(results)
    return results[offset:offset+limit], total
```

**复杂度**：最坏 O(N) 遍历整个题库（最大 1769 题），Python 列表推导式约 0.1-0.5ms，远低于网络请求延迟。无分页的全局 count 也是 O(1)（`len(bank["questions"])`）。

### 13.4 持久化与热更新

```python
# 持久化：修改后完整写入 JSON 文件
def save_bank_to_file(syllabus_id):
    for s in syllabi:
        if s["id"] == syllabus_id and s.get("question_bank"):
            with open(DATA_DIR / s["question_bank"], "w", encoding="utf-8") as f:
                json.dump(bank["questions"], f, ensure_ascii=False, indent=2)

# 热更新：管理员新增/删除题目后无需重启
def reload():
    global _banks
    _banks = {}
    load()
```

---
---

## 14. 设计规范与 UX 指南

### 14.1 视觉风格定义

```css
/* ===== 核心颜色 ===== */
--bg-deep:        #080d18;      /* 深空背景 */
--glass-bg:       rgba(255,255,255,0.04);
--glass-border:   rgba(255,255,255,0.08);
--text-primary:   #e8ecf1;
--text-secondary: #8892a4;

/* ===== 毛玻璃 ===== */
.card {
  background: var(--glass-bg);
  backdrop-filter: blur(24px) saturate(1.2);
  -webkit-backdrop-filter: blur(24px) saturate(1.2);
  border: 1px solid var(--glass-border);
  border-radius: 16px;
}

/* ===== 呼吸光晕边框 ===== */
.card::before {
  content: '';
  position: absolute;
  inset: -1px;
  border-radius: inherit;
  background: linear-gradient(135deg,
    rgba(108,140,255,0.4), rgba(0,255,200,0.2),
    rgba(108,140,255,0.4));
  z-index: -1;
  animation: border-sweep 3s ease-in-out infinite;
}
@keyframes border-sweep {
  0%, 100% { opacity: 0.3; }
  50%      { opacity: 0.7; }
}

/* ===== 粒子网格背景 ===== */
body {
  background-color: var(--bg-deep);
  background-image:
    linear-gradient(rgba(108,140,255,0.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(108,140,255,0.03) 1px, transparent 1px);
  background-size: 60px 60px;
  mask-image: radial-gradient(ellipse at center,
    black 30%, transparent 70%);
}

/* ===== 按钮光泽扫光 ===== */
.btn::after {
  content: '';
  position: absolute;
  top: 0; left: -100%;
  width: 100%; height: 100%;
  background: linear-gradient(90deg,
    transparent, rgba(255,255,255,0.15), transparent);
  transition: left 0.6s ease;
}
.btn:hover::after {
  left: 100%;
}

/* ===== 侧边栏 ===== */
.sidebar {
  background: rgba(10, 15, 28, 0.85);
  backdrop-filter: blur(20px);
  /* 淡彩流光 */
  &::before {
    background: linear-gradient(135deg,
      rgba(138, 43, 226, 0.15),   /* 紫 */
      rgba(70, 130, 255, 0.15),   /* 蓝 */
      rgba(0, 200, 180, 0.1),     /* 青 */
      rgba(100, 220, 100, 0.1),   /* 绿 */
      rgba(138, 43, 226, 0.15)    /* 紫 */
    );
  }
}

/* ===== 代码编辑器 ===== */
.code-editor {
  background: #0a0f1a;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  border: 1px solid rgba(0, 255, 150, 0.2);
  box-shadow: 0 0 20px rgba(0, 255, 150, 0.05);
}
```

### 14.2 动画与过渡规范

| 动画 | 用途 | 实现 |
|------|------|------|
| `page-fade` | 路由页面切换 (方向改变) | `opacity 0.25s + translateY(±8px)` |
| `page-slide` | 同层级子页切换 | `opacity 0.25s + translateX(±16px)` |
| `card-enter` | 卡片入场 | `opacity 0→1 + translateY(12px→0)` |
| `row-reveal` | 列表行交错入场 | `transition-delay: calc(var(--i) * 60ms)` |
| `border-sweep` | 卡片边框呼吸 | `opacity 0.3↔0.7, 3s infinite` |
| `btn-shine` | 按钮扫光 | `::after translateX(-100%→100%), 0.6s` |
| `test-reveal` | 判题结果逐测试点揭示 | 每个测试点 `transition-delay` 递增 |

### 14.3 组件设计原则

1. **考纲图标**：双字母缩写 (abbr) + 考纲颜色 (color)，永远不用 emoji
2. **卡片样式**：统一玻璃态 (`backdrop-filter` + 半透明 bg + 细边框)
3. **交互反馈**：所有可交互元素必须有 hover（位移/光晕/边框变色）和 active 态
4. **滚动条**：统一透明底 + 半透明拇指 (6px 宽)
5. **Loading**：使用 `LoadingSpinner.vue`（科幻风格加载动画）

### 14.4 响应式与可访问性

- 当前设计以桌面端为主（≥1024px）
- 侧边栏支持收缩模式（图标更小、可滚动）
- 编程题 OJ 分栏在窄屏幕 (<900px) 可堆叠为上下布局
- 所有文本颜色满足 WCAG AA 标准 (对比度 ≥4.5:1)

### 14.5 ⚠️ 导出与截图的现代颜色适配

**这是一条硬约定，改导出相关代码前必读。**（2026-09-27 排查「导出失败」时定位）

#### 根因

项目里 `color-mix()` 用了 **1124 处、74 个文件**。而图片/PDF 导出走的是 `html2canvas@1.4.1` —— 一个 2022 年的库，它的颜色解析器：

```js
// node_modules/html2canvas/dist/html2canvas.js:1837
var SUPPORTED_COLOR_FUNCTIONS = { hsl, hsla, rgb, rgba };   // ← 只有这四个
// :1726
throw new Error("Attempting to parse an unsupported color function \"" + value.name + "\"");
```

**Chrome 在 computed value 阶段就把 `color-mix()` 算掉了**，序列化成：

```
color(srgb 0.62549 0.809804 1)      ← 函数名是 "color"，不在表里 → 直接 throw
```

实测四种位置**全都是这个形式**：`color` / `backgroundColor` / `borderColor`、连渐变里的色标。

#### 修法：把已算好的颜色降级，不加依赖

**关键洞察：混色数学不用重算** —— 浏览器已经算完了，只需把 `color(srgb r g b / a)`
转成 `rgba(R,G,B,A)` 写成 inline style（inline 优先级最高，会带进 html2canvas 的 clone）。

`frontend/src/utils/exportColor.js`：`normalizeModernColors(el)` + `withNormalizedColors(el, fn)`。

**这和项目已有约定是一致的**：`stores/theme.js` 的 `withAlpha()` 注释写着
「ECharts canvas 不认 CSS var()/color-mix —— 品牌色半透明需 JS 解析成 rgba」。
同一次主题改版里 **ECharts 适配了、html2canvas 漏了**。所以补共用 util 比引新库更贴既有架构。

#### 实现上的一个坑

第一版是**边读 computed style 边写 inline style**，交替进行会「写一次 → 下次读强制重排」，
资料卡有几百个节点，会明显卡。必须**两趟**：先全读收集、再全写。各只触发一次布局。

#### 连带修掉的静默失败

`EvaluationReport.vue` / `EvaluationTable.vue` 有一字不差的
`if (!reportContentRef.value) return`，而 `pdfExporting` 在 return **之后**才置位。
导出根节点只存在于 `v-else` 分支 → **报告加载中点击什么都不会发生**（没 toast、没 loading、没报错）。
这是与「导出失败」**不同的症状**，容易被当成另一个 bug 去查。已改为明确提示。

---

## 15. 开发与运维

### 15.1 开发工作流

```bash
# 1. 拉取代码
git pull origin main

# 2. 后端开发 (支持热重载)
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 3. 前端开发 (支持 HMR)
cd frontend
npm run dev

# 4. API 测试 (Swagger UI)
open http://localhost:8000/docs

# 5. 题库生成
cd backend
python scripts/seed_all_banks.py              # 全部考纲
python scripts/seed_all_banks.py cet4 cet6    # 指定考纲
python scripts/seed_all_banks.py --dry        # 预览不生成

# 6. 题库统计
python scripts/check_progress.py
```

### 15.2 Git 分支策略

```
main ──── 主分支 (当前工作分支)
  ├── feat/*    功能分支
  ├── fix/*     修复分支
  └── refactor/* 重构分支
```

### 15.3 故障排查指南

| 症状 | 可能原因 | 排查步骤 |
|------|----------|----------|
| 后端启动后 401 | Supabase 项目暂停 / 未配置 | 检查 `.env` SUPABASE_URL/KEY 是否正确；Supabase Dashboard 确认项目 Active |
| 题库查询返回空 | JSON 文件不存在或格式错误 | 查看启动日志 `[题库]` 前缀；检查 `data/*.json` 文件存在且为有效 JSON |
| AI 批改一直失败 | DeepSeek API Key 无效 / 超时 | `curl -H "Authorization: Bearer $KEY" https://api.deepseek.com/v1/models` |
| 代码判题 AC/WA 异常 | 编译器未安装或版本不对 | `GET /subject-plan/code/languages` 检查返回的 available 字段 |
| ~~微信扫码无法回调~~ | 该功能 2026-09-28 已整条移除 | 保留此行仅作历史 |
| 前端 401 不断跳转登录 | localStorage token 过期 | 清除 Application → Local Storage → 重新登录 |
| npm run dev 报错 | node_modules 不完整 | `rm -rf node_modules && npm install` |
| 邮件验证码收不到 | 阿里云 DirectMail 配置 / 发信地址未验证 / 进入垃圾箱 | 检查 `.env` 的 `EMAIL_HOST=smtpdm.aliyun.com`、`EMAIL_PORT=465`、`EMAIL_USE_SSL=1`；DirectMail 控制台确认发信地址可用；检查垃圾箱与 SPF/DKIM |

---

## 16. 已知问题与解决方案

以下内容来自 `PROJECT_LOG.md`（**212 条**已解决问题），此处仅列重要项。
**要查某个具体问题的根因和修法，去 `PROJECT_LOG.md` 按条目号找，那儿才是完整版：**

| # | 问题 | 根因 | 修复 | 影响文件 |
|---|------|------|------|----------|
| 1 | 访问 `/questions` 返回 404 | FastAPI 路由 `/{plan_id}` 先匹配了 `/questions` | 调整路由注册顺序 | subject_plan.py |
| 4 | Supabase 查询延迟高 | 每次 HTTP 往返 ~200ms | 创建`local_question_bank.py` 内存加载 | local_question_bank.py |
| 8 | 掌握度每次 INSERT 新行 | 未查已有记录，字段名也不匹配 DB | 先 SELECT 再 PATCH (EWMA)，字段统一 | subject_plan.py |
| 9 | 同一考纲可堆积多个计划 | submit_diagnosis 不检查已有计划 | 提交前 `_get_user_plan()` 防重复 | subject_plan.py |
| 10 | 每日任务题目重复 | 不同任务独立查题，无去重 | 累计 `used_ids` 传递 | subject_plan.py |
| 22 | 考纲无概览入口 | 默认直接进题库 | 新增「概览」Tab 首页 + 行动按钮 | SyllabusDetail.vue |
| 26 | 管理后台多处不可用 | 题库考纲硬编码、公告缺 column、API 格式不一致 | 全部重写 + SQL 补字段 + 统一数据格式 | admin/* |
| 29 | Supabase 暂停全站 401 | 所有端点强依赖 `get_current_user` | 读操作免认证，user_id 可选 | subject_plan.py |
| 31 | Piston 公共 API 关闭 | GFW 屏蔽 + Piston 2026-02 停服 | winget MinGW 本地编译 | code_runner.py |
| 32 | AI 生成的 JSON 大量解析失败 | 截断、嵌套、尾逗号、markdown 包裹 | 括号计数 + 回退 + 剥离 + 类型过滤 | seed_all_banks.py |
| 34 | 无微信扫码登录 | 小程序有但网页版没有 | 公众号测试号 OAuth + 扫码轮询 ⚠️ **2026-09-28 整套移除**（测试号是开发工具不该上生产；个人主体也做不了网页微信登录） | auth.py |
| 35 | 微信登录不安全（扫码即创建用户） | 自动创建用户有冒用风险 | 区分 login/bind 模式，login 必须已绑定 ⚠️ **2026-09-28 反向改回**：小程序端改为「微信一键登录**直接建号** + 之后可补邮箱密码」，不再有 bind 模式（见 5.11） | auth.py |

**2026-10-15 那批（都是真库上才暴露的，详见 `PROJECT_LOG.md` 172~183 条）：**

| 问题 | 根因 | 修法 |
|---|---|---|
| **77 个端点零鉴权** | 写操作身份只认请求体里的 `user_id` | 核过三端后补 **26 个** + 结构性护栏测试。⚠️ 补之前必须核三端，`/subject-plan/syllabi` 是游客流程，加锁当场断 |
| **安全中心总览整页 502** | `since.isoformat()` 产出 `+00:00`，手工拼进 URL 后 **`+` 等于空格** → PostgREST 400 | 全部改走 httpx `params=` |
| **社区搜索永远「没有结果」** | `ilike.%{}%` 里的 `%` 原样进 URL → 非法转义 → **Cloudflare 1101 → 500**，又被 `!= 200 → 空列表` 吞掉 | 换 `*` 通配符 + `ilike_term()` 编码搜索词 |
| **社区动态流 `total` 恒为 0** | `count=exact` 是**请求头**不是查询参数，写成参数回 `PGRST100` | 改请求头 + `limit=1`，从 `Content-Range` 读数 |
| **清白计时器被凭空掐断** | 加分规则在满分边界也写 `delta=0` 流水，而 `streak_days` 按 `delta<=0` 判违规 | 只有**扣分**规则才写边界流水 |
| **真实 IP 恒为 127.0.0.1** | 线上经 Nginx，`request.client.host` 是本机 | `utils/client_ip.py`；判据是 `is_via_trusted_proxy()`，**不是「peer != ip」**（方向相反） |
| **模型 API 抖动导致全站掉分** | `check_content_safety` 是 fail-closed 的，服务挂了也返回"不安全" | 用 `SERVICE_UNAVAILABLE` 把「判定违规」和「服务不可用」分开，只有前者扣分 |
| **一个人在等出题，全站其他人跟着卡** | `call_llm` / `call_qwen` 是同步阻塞的（超时 55s），却在协程里直接调 | 网关收口处用 `asyncio.to_thread` 一次修掉（既有问题，非本轮引入） |

---

## 17. 微信小程序端

> 代码位于 **`D:\jizhi-miniapp`**，独立于本仓库，**不受版本控制**（改动前请手工备份）。
> 复用本仓库的同一套 FastAPI 后端，无独立服务端。

### 17.1 端定位与技术栈

| 项 | 值 |
|---|---|
| 框架 | uni-app 3（`3.0.0-5010520260709002`）+ Vue 3.4 组合式 API |
| 编译目标 | 微信小程序（`mp-weixin`），appid `wx6db1f1a6e3f3969c` |
| 状态管理 | Pinia（`stores/auth.js`、`stores/theme.js`） |
| 后端地址 | `utils/constants.js` 按 `NODE_ENV` 切换：dev → `localhost:8000`，build → `https://api.jizhi-learn.com` |
| 规模 | 42 个页面 / 全部 `<script setup>` |

**页面写法约定**：42 个页面无例外全部使用 `<script setup>`，模板根节点为单个 `<view>`。

### 17.2 导航形态（与网页端对齐，无底部 TabBar）

网页端的应用外壳不是多 Tab 站点，而是**小基主界面 + 18 项弧形轮盘**（`Home.vue` 仅 19 行，整个是 `<XiaojiCall/>`）。小程序按同一形态实现：

- 底部 5 Tab **已撤**（`CustomTabBar.vue` 已删除）
- 小基首页承载 **18 项功能宫格**，另设**全局搜索页** `pages/search/index`（对齐网页端 Ctrl+K）
- 每个一级页面顶栏都有 🔍 入口
- `uni.switchTab` 在项目中已不存在

**跳转规则（`utils/constants.js`）**：

| 场景 | API | 原因 |
|---|---|---|
| 一级模块平级切换 | `goTop(url)` → `redirectTo` | 替换当前页，栈深度恒为 2，**原生导航栏会画返回箭头** |
| 回首页 | `goTop()` 内部走 `reLaunch` | 首页是根，不该有返回 |
| 二级页面 | `navigateTo` | 保留返回 |
| 自定义导航栏页面的返回 | `goBackHome()` | 能退就退，退不了回首页 |

> ⚠️ **踩过的坑**：曾用 `uni.reLaunch` 做一级模块切换，结果 `reLaunch` 清空页面栈、栈里只剩自己，**微信原生导航栏认为「没地方可回」就连返回箭头都不画**，那些页面进去出不来。改用 `redirectTo` 解决。
> `学科计划` / `我的` / `小基` / `搜索` / `登录` 五页是 `navigationStyle: custom`（无原生栏），需自绘左上角返回。

### 17.3 双主题系统（浅色 / 深色）

**刻意不同于网页端的四轴主题**（背景/组件/主题/字体 + 外观码分享 + 适配度打分）。小程序只做两档，理由：四轴的复杂度在小程序上收益极低。

| 项 | 实现 |
|---|---|
| 模式 | `'system'`（默认，跟随系统）/ `'light'` / `'dark'` |
| 持久化 | `uni.setStorageSync('jizhi-theme-mode')` |
| 系统监听 | `uni.onThemeChange`，需 `manifest.json` 开 `"darkmode": true`（否则读不到系统主题） |
| 入口 | 设置页「外观」分区，分段控件 |
| token 定义 | `App.vue` 全局 `<style>`，两套值挂 `.t-dark` / `.t-light` |
| 挂载 | 页面根节点 `:class="themeStore.rootClass()"` |

**token 清单（约 25 个）**：背景 4 / 表面 3 / 描边 2 / 弹窗与遮罩 2 / 吸底栏 1 / 文字 4 / 品牌 5 / 语义 6。

**原生导航栏联动**：`uni.setNavigationBarColor` 只作用于**当前页**。用户改完主题返回其他页面时，那些页面的原生栏仍停在旧色，顶部出现割裂边。解法是 `main.js` 里一个全局混入：

```js
app.mixin({ onShow() { useThemeStore(pinia).syncChrome() } })
```

比在 42 个页面各写一遍 `onShow` 可靠。

> ⚠️ `page` 元素拿不到主题类（它没有 class），`App.vue` 里 `page { background-color: var(--bg) }` 只能是深色默认值。浅色下真正露出的底色由两处兜住：根 view 的 `min-height:100vh` + 自带背景，以及运行时 `uni.setBackgroundColor`（管回弹区）。

### 17.4 分类色板与页面色调

**配色分工（重要）**：

- **语义色**（`--success` / `--warning` / `--danger` 及 `-soft`）**只表状态**——对错、警告、分数档位
- **分类色**（`--c-<hue>` / `--c-<hue>-soft`）**只表归属**——模块、学科、分类、分组

两者严格分开，不可混用。

**9 个色相**：`red` `orange` `amber` `green` `teal` `cyan` `blue` `violet` `pink`

**页面色调 `--tone`**：`stores/theme.js` 按**路由前缀**推导（`ROUTE_TONE` 表），根节点挂 `tone-xxx` 类，页面内标题统一引用 `var(--tone)`。于是每个模块自动带自己的色，不必逐页写死。认不出路由时回落品牌色。

| 模块 | 色调 | 模块 | 色调 |
|---|---|---|---|
| 小基 / 个人画像 / 登录 | violet | 学程 / 时间胶囊 | amber |
| 个人中心 / 学科计划 / API | blue | 社区 / 计时器 / 工具箱 | orange |
| 设置 / Q&A | teal | 评估中心 / 智能体中心 | pink |
| 资源库 / 消息中心 / 搜索 | cyan | 词条本 / 打卡 | green |
| 视频库（未接入） | red | | |

> ⚠️ **两个必须遵守的顺序约束**：
> 1. `.tone-*` 规则必须排在 `.t-dark` / `.t-light` **之后**——两者特异性相同，靠源码顺序决胜。写在前面会被 `--tone` 的兜底值覆盖，色调永远出不来。
> 2. `rootClass()` 是**函数不是 computed**——路由是页面级状态，computed 会被 Pinia store 单例缓存，第二个页面拿到的还是第一个页面的色调。

### 17.5 包体积与启动优化

微信主包**硬限制 2 MB**，开发者工具建议线 1.5 MB。

| 项 | 改前 | 改后 |
|---|---|---|
| 主包精确体积 | **2.32 MB（超硬限制，无法上传）** | **0.99 MB** |
| `static/` | 1724 KB | 366 KB |
| 页面数 | 42 | 42 |

**做法**：

1. **图片转 WebP + 缩放**（省 1358 KB）
   - 5 张 xiaoji 形象图：415–426px → 360px，`216 KB/张 → 17 KB/张`
   - 26 个图标：200×200 → 128×128，`630 KB → 254 KB`
   - 图标实际显示仅 `46rpx`（3x 屏需 69px），原图大了 3 倍
   - **用 WebP 而非 JPEG**：xiaoji 有 20–25% 全透明像素（角色抠图），JPEG 不支持透明会出白框
2. **按需注入**（`manifest.json` → `mp-weixin.lazyCodeLoading: "requiredComponents"`）
   - 本项目**无任何自定义组件**（`components/` 为空，无 `usingComponents` 声明），开启零风险
   - 收益主要在**页面**：42 个页面之前启动时全部注入执行，开启后只注入当前页

### 17.6 隐私接口与合规

**实际使用的隐私接口（仅 2 类）**：

| 接口 | 微信隐私类别 | 用在哪 |
|---|---|---|
| `chooseMedia` ×3、`chooseImage` ×1 | **选中的照片或视频信息** | 小基识图、发动态配图、私聊发图、OCR 拍照识别 |
| `setClipboardData` ×1 | **剪切板** | 评估表「复制诊断结果」 |

**不涉及**：位置、麦克风/录音（TTS 是**播放**，走 `InnerAudioContext`，非隐私接口）、用户信息（登录走 `uni.login` 拿 code，非 `getUserProfile`）、手机号、通讯录、蓝牙、微信运动。

**上线前必须在微信公众平台配置**：「设置 → 服务内容声明 → 用户隐私保护指引」勾选上表两类。**不勾的后果**：用户首次用到时不弹授权框，接口直接失败——识图、发图、复制诊断全部不可用。此项仅在后台配置，代码改不了。

> ⚠️ `manifest.json` 里的 `permission.scope.userLocation`（"用于展示学习打卡地理位置"）是**早期残留**，代码中零调用。提审时可能被审核员质疑。
> 将来真要做定位，**必须同时在 `requiredPrivateInfos` 里加 `"getLocation"`**——2022 年后微信要求如此，光写 `permission.desc` 不够，调用会直接失败。

### 17.7 与网页端的有意差异

用户定调原则：**「能上的就上，上不了的就不上，不要低质量」**。以下为**刻意不做**，非遗漏：

| 模块 | 为什么不上 |
|---|---|
| **视频库** | 网页端**没有 mp4**——库里是 mp3 音轨 + JSON 分镜脚本，播放靠前端 canvas 实时绘制。小程序 `<video>` 无源可放；重写播放器约 2000 行。真要上得**后端加 mp4 合成产线** |
| 个人画像 3D 维度宇宙 | three.js + CSS3DRenderer 需要 DOM。已改 **2D 九维版**，信息量一条没少 |
| 全双工语音通话 | 小程序录音无 AEC，外放会把 AI 的声音录回去，抢话逻辑必自激 |
| B站 iframe / PDF 导出 / 本地视频抽帧 | 域名白名单 / 无对应能力 / canvas 不接受 video 元素 |

### 17.8 全量 token 化（已完成）

42 个页面的硬编码色值已全部迁到 CSS 变量：

```
984 处硬编码 hex  →  1346 处 var()
残留 28 处为有意保留（品牌渐变配白字、模型厂商品牌色等内容色）
```

> ⚠️ **迁移时的两个硬约束**（将来再加色值务必遵守）：
> 1. **颜色替换只能作用于 `<style>` 块**。项目里有 93 处颜色是 **JS 数据**，且 `hexToRgba()` 会解析 hex 字符串——盲替会直接打断它们。
> 2. **深色 rgba 是单独的坑**：`rgba(15,23,42,0.92)` 这类既不是 `#0f172a` 也不是白色叠加，初次迁移整类漏掉，导致浅色模式下 7 处吸底栏/弹窗仍是黑块。现由 `--bar` / `--sheet` 承载。

### 17.9 已知未验证项（截至 2026-09-18）

**小程序从未真机 / 开发者工具实测过**，只跑通了编译。以下全部待验证：

| 项 | 状态 |
|---|---|
| 双主题实际观感、浅色配色定稿 | 对比度已算过（文字四档 ≥3:1、9 个分类色全部达标），但**观感未经肉眼确认** |
| WebP 兼容性 | 微信 `<image>` 支持 webp（iOS 需基础库 2.9.0+），**未实测** |
| `darkmode: true` 副作用 | 开启后微信会给原生组件套深色样式，已加运行时覆盖 |
| 按需注入后页面表现 | 无自定义组件、风险极低，但官方要求修改后必须确认表现正常 |
| 隐私接口授权弹窗 | 依赖后台配置，配好后需真机验一次识图与复制 |
| 后端接口实际返回 | 接口层已核对（95 个端点全部存在、零方法不匹配），但**带登录态的返回内容未验** |

**下一步应该是实跑，而不是继续加功能。**

### 17.10 2026-09-23 视觉大轮（43 页放大 + 上色）

用户：「适当的放大一些东西，然后多彩一些，**要按照两种背景色分配不同的多彩**」+「视觉上要让用户感觉这个小程序有意思」。范围选的是**全项目 43 个页面一起**。

#### 先派审计摸底数，结论出乎意料

> **九色分类色板基本是死代码** —— `var(--c-*)` 全项目**只有 2 处活的引用**；
> `--tone-soft` **0 消费者**，而它正是用来做彩色底托的；
> `--tone` 有 32 处，**每一处都只是标题的文字颜色**。

量化底数：135 处 ≤56rpx（28px）的尺寸声明散在 34 个文件；五个「尺寸源头」（8rpx 进度条轨道 15 文件、72rpx 控件框 18 文件、80rpx 14 文件…）；`<style>` 里 108 处颜色字面量；**147 处颜色写在 `<script>` 里**（24 个文件，通过 `:style` 注入，**结构上不跟主题**）。

#### 尺寸：36 个文件 / 117 条规则

| 模式 | 变化 |
|---|---|
| 进度条轨道 | 8rpx (4px) → **14rpx (7px)** |
| 控件 / 头像框 | 72rpx → **88rpx** |
| 主按钮 / 列表头像 | 80rpx → **96rpx** |
| 状态圆点 | 14rpx → **20rpx** |
| 小色块 / 编号圆 | 34→44、44→56、52→64、56→68、60→72 |

**头像类必须宽、高、圆角三个值一起改** —— 只改 height 会变成椭圆。这条写进脚本判断里了。

#### 浅色主题的真 bug（15 处，已修）

| bug | 症状 |
|---|---|
| 分类色写死成深色值 | 浅色下**色相错 + alpha 只有 0.10（该 0.18）** |
| 同一按钮两个红 | 底 `#f56c6c`（Element-UI 红）、字 `#f87171`（深色 `--danger`） |
| 深色 brand 当描边 | 白卡上几乎看不见 |
| 深色遮罩 | 浅色下比该有的暗一倍 |
| 选中态用错靛蓝 | 6 个文件，每个选中描边都是错的 |

#### 一条规则点亮 29 个页面

```css
.sec-title, .page-title, .block-title, .section-title, .action-title, .group-title {
  background: var(--tone-soft);
  border-left: 8rpx solid var(--tone);
  border-radius: 0 12rpx 12rpx 0;
  padding: 6rpx 18rpx;
}
```

只加背景和左右内边距，**不动 `display` 与字号**，避免打乱各页排版。

#### 根背景（43 页共用）

原来只有 **2 个同色（品牌靛蓝）光晕**，所以整页是「空」的。新增三档彩色氛围光，**深浅两套是两组不同的值**：

```
深色：rgba(167,139,250,.11)  rgba(56,189,248,.075)  rgba(244,114,182,.075)
浅色：rgba(124,58,237,.075)  rgba(2,132,199,.055)   rgba(219,39,119,.05)
```

**浅色必须压得更低** —— 白底会把颜色冲淡，给高了就糊成一片脏色。

#### emoji → uni-icons

26 个 WebP 图标混了四种风格（3D 渲染插画 / 扁平单色），不适合当 UI 小图标。改用 `uni-icons`。

**⚠️ 先验证字体会不会加载**：微信的 `loadFontFace` **不认本地文件路径**，必须 base64 或 https 白名单域名。如果 uni-icons 从 CDN 取字体，小程序里会整片豆腐块——比 emoji 更糟。
**先只加一个图标构建，查产物**：`uni-icons.wxss` → `url(data:font/ttf;base64,...)` —— **base64 内联**，不依赖网络、不需要配域名白名单。161 个图标，整个 wxss 54 KB。

#### 胶囊避让：全项目只留一处

根因不只是位置：页面用 `env(safe-area-inset-top)` 定位顶栏，而**这个值在安卓上常常是 0**，顶栏会整体顶进状态栏和胶囊里。

全项目 **18 个页面自绘顶栏**，但只有**自定义导航栏**的会被胶囊压到（5 个页面）。胶囊几何计算本来散在 4 处 —— **这个 bug 就是这么来的：首页有留白、搜索页漏了**。收进 `utils/constants.js` 的 `getNavMetrics()`，4 个页面统一成一行 style。

> **同一个算式出现第二次时就该抽出来。**

#### ⚠️ 本轮未验证

**所有改动只验证到「编译通过」** —— 没有进过微信开发者工具，没有真机实测。从「个人中心重做」到「117 条尺寸规则 + 29 页上色」，**全部没有肉眼确认过**。验证清单见 17.9。

---

## 18. 桌面版（Tauri 壳）

> **2026-09-27 立项，09-28 加桌宠，09-29 补齐轮盘与设置。**
> 产物在 `_devtools/jizhi-desktop/` —— 刻意放在 `project1` 仓库**之外**，
> 不会被提交、也不会被部署脚本带上。

### 18.1 定位与技术栈

| | |
|---|---|
| 框架 | Tauri **v2**（Rust 壳 + 系统 WebView2） |
| 安装包 | **1.4 MB**（对比 Electron 同功能约 150 MB —— 国内下载体验差距是决定性的） |
| 与网页端的关系 | **不是重写**，是壳。主窗口直接加载线上站点 |
| 与小程序的关系 | 无。桌面版是「网页端 + 桌面能力」，不是第四套 UI |

**为什么是「加载线上站点」而不是本地打包前端**：

- 零 CORS 问题（来源即站点自身）
- 网站一更新，客户端就是最新的，**不需要做前端更新机制**
- 代价：**桌面版依赖网页端已部署**。前端没上线，桌面版跟着一起停摆
  —— 这条在打包流程里是硬约束，见 18.7

### 18.2 双窗口模型

| | `main` | `pet`（桌宠） |
|---|---|---|
| 内容 | 远程站点 `https://www.jizhi-learn.com` | 壳内本地 `ui/pet.html` |
| 尺寸 | 1600×1000（**设计宽度**，见下） | 220×220（基准，可被设置页缩放） |
| 装饰 | `decorations: false` —— 无边框，窗口按钮由**网页端**画 | 无边框、透明、`alwaysOnTop`、`skipTaskbar` |
| 焦点 | 常规 | `focus: false` —— 不抢焦点，不打断你正在做的事 |

**设计宽度 1600 不是随手定的**。项目里有一条居中补偿规则
`@media (max-width:1500px) { .call-main { padding-left:420px } }`，
`padding-left: P` 会把内容中心推到 `视口中心 + P/2`（实测 1440 宽时右偏 210px）。
桌面版用 Tauri 的**浏览器缩放**把视口钉在 1600，那条媒体查询永不触发，小基才是真居中。

⚠️ **不能用 CSS `zoom` 代替**：`zoom` 不放大布局视口，`100vh` 仍按真实视口算
（内容画不满窗口、底部露底色），且媒体查询照样按真实宽度触发 —— 等于没缩放。

### 18.3 桌宠

桌宠是**桌面级**的：独立透明置顶窗口，与主窗口并存。

> **2026-12-02 Flutter App**：Tauri 桌面壳已计划弃用；Flutter 端新增
> **App 内桌宠**（不是系统级独立窗口）——设置 → 桌宠 开关，
> 盖在窗口右下角、可拖动，位置存 SharedPreferences；点它回首页聊天，
> 长按收起；图片 `BoxFit.contain` 不裁剪。旧的 Tauri 方案见本节下文。
> Flutter 布局约定（2026-12-02）：首页小基窄屏 156 / 常规 238 / 宽屏 286；
> 右侧栏卡片 `spaceEvenly` 分布、底部不留大空；`JzPage` 内容区默认
> `SizedBox.expand` 撑满可用高度。

> ⚠️ **2026-10-08 订正**：本节此前写着「关掉主程序也还在」，**已被退出逻辑推翻**。
> `src-tauri/src/main.rs` 里主窗口的 `CloseRequested` 是
> `api.prevent_close()` + `app.exit(0)` —— **关主窗口 = 整个进程退出**，桌宠一起没。
> 这么定是因为：项目没有托盘图标，而桌宠又被刻意做成不提供「打开主窗口」的入口
> （2026-09-28 定），若主窗口关了而进程还活着，用户就**再也找不回来**了。
> （此前窗口状态一直存不下来（`%APPDATA%\com.jizhi.desktop` 恒空），也正是因为
> 进程从来是被强杀的、没优雅退出过。）
>
> ⚠️ **这段退出逻辑直到 2026-10-17（v0.1.1）才真正到达用户** —— 它写于 **10-01**，
> 而安装包停在 **09-30**，整整 16 天没被编译进去。在此之前，线上客户端跑的正是
> 本节描述的「幽灵进程」状态。完整时间线与排查手法见 **§18.9**。

#### 交互：悬停轮盘（2026-09-29 定稿）

| 手势 | 行为 |
|---|---|
| 鼠标移入小基 | 轮盘展开，窗口从 220 长到 340（**中心不动**） |
| 滚轮上下 | 转着选，**循环**（到底绕回开头） |
| 左键单击 | 确认选中项；有下级的进第二层，**内层同一套操作** |
| 右键 / Esc | 退回上一层；已在第一层则整体收起 |
| 按住拖动 | 换位置 |
| 鼠标移开 | 收起轮盘 |

**第一层四项**（可在设置页逐项开关）：`🎙 语音` · `🎨 换个样子` · `⏱ 专注计时` · `👋 先躲起来`。

**两种特殊的层**：

- `kind: 'look'` —— **滚动即预览**。滚到哪一项小基当场变脸，不必确认；
  确认才固定，退回则还原成进来之前那张脸。
- `kind: 'dial'` —— **转盘**。不是固定几个选项，滚动连续调时长（5–90 分钟，另有「停止」档），
  当前值固定在正上方，滚动时整圈数字一起变 —— 看着像表盘在转。

#### 两个必须记住的实现约束

**① 无焦点的窗口照样收得到滚轮。** 已实测：鼠标悬停在桌宠上滚动，
窗口 `hasFocus=false` 也能收到；鼠标移开再滚，一次都收不到。
所以**不需要在移入时 `setFocus()`** —— 那会在用户打字时把焦点夺走。
（依赖 Windows 的「悬停时滚动非活动窗口」+ WebView2 支持。）

**② 展开与收起必须用同一个锚点。** 展开用 `center`、收起用默认的右下角，
300 多像素的差会让小基整个平移一下。表现就是用户报的「松开鼠标它自己挪了一点点」。

#### 「先躲起来」不能关

它是**收起桌宠的唯一入口**（没有托盘图标、没有别的恢复路径）。
设置页里刻意**不给它开关**（`pinned: true`）—— 关掉它 = 桌宠再也收不起来。

#### 专注计时

到点小基换「开心」脸并冒一句话。计时中脚下显示 `⏱ 24:31`。
选择的时长走转盘层，第二层。

### 18.4 配置桥：为什么需要它

**桌宠窗口与主窗口是两个不同的 origin**（一个是本地 `pet.html`，一个是远程站点）。
同源策略下，桌宠**读不到主窗口的 localStorage** —— 拿不到登录 token、
不知道后端地址、也不知道用户在设置页选了什么。

所以由主窗口把这三样**推给壳**（只存内存、不落盘，它是令牌），桌宠再问壳要：

| 通道 | 内容 | 为什么不能写死 |
|---|---|---|
| `set_pet_token` | 登录 JWT | 退出登录时推空串 |
| `set_pet_api_base` | 后端地址 | 开发是 `localhost:8000`、生产是 `api.jizhi-learn.com`，写死在 html 里必有一边是错的 |
| `set_pet_prefs` | 设置页里的偏好（轮盘项开关、尺寸） | 见下 |

**偏好走的是「改动即广播」，不是轮询。** `set_pet_prefs` 存下之后会
`emit("pet-prefs")`，桌宠监听后立刻重渲染。

> 这条是踩坑换来的：第一版桌宠是轮询取配置的，而且轮询被写成
> `if (!cfg.token) await loadCfg()` —— 语义变成「只有还没拿到才去要」，
> token 一到就**再也不回读**。结果设置页改了开关，桌宠毫无反应。
> 事件驱动之后是即时的，轮询只留作兜底。

### 18.5 ACL：Tauri v2 权限的两个坑

`src-tauri/permissions/app-commands.toml` 声明允许的命令。**这个文件是必须的**：

1. **Tauri v2 默认拒绝所有插件命令**，不显式授权则自绘标题栏的按钮**静默失效**
   —— 点了毫无反应、无任何报错。
2. **壳自定义的 `#[tauri::command]` 不会自动获得许可。** 本地页面调用一般没事，
   但本项目主窗口加载的是**远程站点**，远程内容受 ACL 管辖。没声明的命令会被拒，报错是
   `<命令名> not allowed. plugin not found`。
   **「plugin not found」极具误导性** —— 它让人以为插件没装，实际是「这个命令不在许可名单里」。

另需 `capabilities/default.json` 里的 `remote.urls` 声明远程源，
否则权限只对本地页面生效——**等于没配**。

#### Rust 侧命令清单

| 命令 | 用途 |
|---|---|
| `save_file` | 原生「另存为」（导出 PDF/图片走它，不走浏览器下载栏） |
| `open_external` | 外链交给系统浏览器（只放行 http/https，防命令注入） |
| `app_version` | 壳的版本号（网页端无从知道壳的版本，只能问壳） |
| `show_main_window` | 拉主窗口到前台。**当前无调用方**（用户定：桌宠不打开主窗口） |
| `set_pet_visible` / `is_pet_visible` | 桌宠显隐 |
| `set_pet_token` / `set_pet_api_base` / `set_pet_prefs` | 配置桥（18.4） |
| `get_pet_config` | 桌宠一次性取回 token + 后端地址 + 偏好（少一轮 IPC） |
| `set_pet_size` | 改窗口尺寸，带 `anchor`：`center`（轮盘，中心不动）/ 默认右下角（语音面板） |

### 18.6 ⚠️ 开发配置：`tauri.dev.conf.json` 是**死文件**

**Tauri v2 只认这五个平台配置名**：
`tauri.{linux,windows,macos,android,ios}.conf.json`。
**没有 `.dev.` 这一档。**

本项目曾把 dev 用的地址写进 `tauri.dev.conf.json`，
**它从来没被读过** —— 于是 `tauri dev` 里主窗口一直加载的是**线上站**
（base 配置里的生产地址），表现为「本地改了半天看不到变化」。
更糟的是它**静默**：没有任何报错，只是行为和你预期的不一样。

**正确做法是 CLI 的 `--config`**（`package.json`）：

```json
"dev": "tauri dev --config src-tauri/tauri.dev.conf.json"
```

**不能改名成 `tauri.windows.conf.json`** —— 那个名字在 `tauri build` 时也会生效，
会把**生产安装包**指到 `localhost:5173`，装出来的客户端直接白屏。

> **验收信号**（改完必须看这三个，缺一不可）：
> ① Vite 上出现 **ESTABLISHED 连接**；② 落地页消失；③ 右上角出现窗口控制按钮。

### 18.7 打包与发布

```bash
cd _devtools/jizhi-desktop
npm run dev     # 开发：主窗口加载 localhost:5173
npm run build   # 产出 src-tauri/target/release/bundle/nsis/JIZHI_x.y.z_x64-setup.exe
```

**⚠️ 顺序是硬约束：先部署网页前端，再打安装包。**

桌面版加载的是线上站。前端没上线就打安装包，用户装到的是**旧前端 + 新壳**：

- 没有窗口控制按钮 → **无边框窗口既拖不动也关不掉**
- 没有落地页跳过 → 装了客户端还看一遍营销页
- 没有桌宠开关 → 设置了也打不开

（用户拿到的是一个必须用任务管理器杀的窗口。这条在 09-27 和 09-28 各记过一次。）

### 18.8 已知未验证项

| 项 | 状态 |
|---|---|
| 桌宠的行为验证 | 09-29 实测了：轮盘展开/收起、中心不动、贴边夹取、滚轮选择、换表情实时预览、缩放联动。**语音面板（按住说话 → TTS）未实测** |
| 语音输入 | 用浏览器自带 `SpeechRecognition`（WebView2），**不是**服务端 ASR（服务器缺 `websocket-client`，`/xiaoji/asr` 一直 500） |
| 开机自启 | 用 `tauri-plugin-autostart`，开关状态**问壳要**（注册表 Run 项才是真相）。**未实际重启验证过** |
| 打包安装包 | ~~现存安装包是 09-27 的，不含桌宠~~ —— **2026-10-17 已重打为 0.1.1**（含桌宠与幽灵进程修复）。详见 §18.9 |
| 真机验收 | 只在本机跑过 |

### 18.9 关闭行为：幽灵进程与「修复未编译」的教训（2026-10-17）

**用户报的现象**：「每次关闭之后，要在任务管理器结束任务才能再次打开」。
症状出在**启动**，病根在**退出** —— 这是整件事最容易查错方向的地方。

#### 幽灵进程是怎么来的

`pet` 窗口在 `tauri.conf.json` 里是 `visible: false` 建出来的 ——
**看不见，但它是被真实创建出来的**。而 Tauri 的默认退出条件是「所有窗口都关闭」：

1. 点关闭 → 前端 `winClose()` → `getCurrentWindow().close()` → 主窗口被**销毁**
2. `pet` 还在 → 进程不退出 → 留下一个**没有可见窗口的进程**（任务栏没有、桌宠也看不见）
3. 再点桌面图标 → `tauri-plugin-single-instance` 把新进程拦下（**新进程自己退了**），
   转而在**老进程**里跑回调，想把 `main` 拉回前台
4. 可 `main` 已经没了，`get_webview_window("main")` 返回 `None` → 回调什么都没做
5. 用户看到「点了没反应」，只能去任务管理器

#### 🎯 真正的教训：修复 10-01 就写好了，16 天没被编译进安装包

| | 时间 |
|---|---|
| 安装包 `JIZHI_0.1.0_x64-setup.exe` | 09-30 12:42 |
| `D:\JIZHI\jizhi.exe`（用户在跑的） | 09-30 12:42 |
| `src-tauri/src/main.rs`（含修复） | **10-01 14:33** |

→ **报「修好了但没用」时，第一件事是比对构建产物的 mtime 和源码的 mtime**，
比读代码猜快一个数量级。`find -newermt` 确认 09-30 12:42 之后整个桌面工程
**只有 `main.rs` 一个文件动过**，所以重建一次就够，不会有别的东西跟着变。

#### 排查手法（可复用）：看进程的窗口标题

拿到可疑进程后，看它的**窗口标题**即可确诊：

- 幽灵进程只剩 `single-instance` 的 IPC 辅助窗口，标题是 **`com.jizhi.desktop-siw`**
  （`siw` = single instance window）
- 应用真正的主窗口标题是 **`JIZHI`**（`tauri.conf.json` 里配的）

**只剩 `-siw`、没有 `JIZHI` = 确诊幽灵。** 这比翻代码快得多，而且能直接判定
「这个进程还有没有救」——有 `JIZHI` 就是活着的正常窗口，别杀。

#### 顺带修好的两件事

都是「进程从来没优雅退出过」的后果：

- **窗口大小/位置从来没被记住** —— `window-state` 插件只在**优雅退出**时落盘，
  所以 `%APPDATA%\com.jizhi.desktop` 一直是空的
- **强杀会丢最近的 localStorage 写入** —— WebView2 没机会刷盘

#### ⚠️ 版本号必须提，不能只重打包

`routers/download.py` 的 `_parse_version()` 是**从安装包文件名里正则抠版本号**的
（`JIZHI_(\d+\.\d+)_x64-setup.exe`），目录里**没有任何别的元数据**。
版本号不变的话，已装 0.1.0 的人永远收不到更新提示（比对结果恒为 0）。

另注：`_latest_installer()` 取包是 `max(files, key=mtime)` —— **按修改时间，不是按版本号**。
所以 `backend/static/downloads/` 里最好只留一个 exe；留着旧的虽然眼下 mtime 更老不会被选中，
但以后手工拷文件、或从别处覆盖过来很容易把 mtime 弄错，结果线上发出旧版本。
换包时把旧的删掉。

---

## 19. 附录

### 19.1 环境变量完整参考

| 变量 | 必需 | 默认值 | 说明 |
|------|------|--------|------|
| `DEEPSEEK_API_KEY` | ✅ | — | DeepSeek API 密钥 |
| `DEEPSEEK_BASE_URL` | ❌ | `https://api.deepseek.com` | 自定义 API 端点 |
| `SUPABASE_URL` | ✅ | — | Supabase 项目 URL |
| `SUPABASE_KEY` | ✅ | — | Supabase anon/public key |
| `SUPABASE_SERVICE_ROLE_KEY` | ✅ | — | Supabase service_role key |
| `EMAIL_HOST` | ✅ | — | SMTP 服务器地址（阿里云 `smtpdm.aliyun.com`） |
| `EMAIL_PORT` | ❌ | `465` | SMTP 端口（SSL） |
| `EMAIL_USER` | ✅ | — | 发信地址（`notice@jizhi-learn.com`） |
| `EMAIL_PASSWORD` | ✅ | — | DirectMail 发信密码 |
| `EMAIL_RECEIVER` | ❌ | — | 兜底收件人（数据库查询管理员失败时） |
| `EMAIL_FROM_NAME` | ❌ | `基智` | 收件箱显示的发件人名称 |
| `EMAIL_REPLY_TO` | ❌ | — | 默认 Reply-To |
| `EMAIL_USE_SSL` | ❌ | `1` | 465 端口走 SSL |
| `WECHAT_WEB_APPID` | ❌ | — | 公众号测试号 appID |
| `WECHAT_WEB_SECRET` | ❌ | — | 公众号测试号 appsecret |
| `WECHAT_MP_APPID` | ❌ | `wx6db1f1a6e3f3969c` | 小程序 appID |
| `WECHAT_MP_SECRET` | ❌ | — | 小程序 appsecret |
| `JWT_SECRET` | ❌ | `jizhi-dev-...` | JWT 签名密钥 |
| `JWT_ALGORITHM` | ❌ | `HS256` | JWT 算法 |
| `JWT_EXPIRE_HOURS` | ❌ | `720` | JWT 过期时间（30天） |
| `FRONTEND_URL` | ❌ | `http://localhost:5173` | 前端地址 |
| `BACKEND_EXTERNAL_URL` | ❌ | `http://localhost:8000` | 后端外网地址。**当前无消费方**（原用于微信 OAuth 回调，该功能已移除） |
| ~~`VOLC_ACCESS_KEY`~~ | — | — | ⚠️ **已移除**，代码里无消费方（2026-08-25 LLM 全量收编） |
| ~~`VOLC_SECRET_KEY`~~ | — | — | ⚠️ 同上 |
| ~~`ARK_API_KEY`~~ | — | — | ⚠️ 同上 |
| `DASHSCOPE_API_KEY` | ✅ | — | 阿里云百炼（千问）—— TTS / 识图 / 视频脚本 |
| `XUNFEI_APPID` | ❌ | — | 科大讯飞 APPID（**仅 ASR 还在用**） |
| `XUNFEI_API_KEY` | ❌ | — | 科大讯飞 API Key |
| `XUNFEI_API_SECRET` | ❌ | — | 科大讯飞 API Secret |
| `REDIS_HOST` | ❌ | `localhost` | Redis 主机 |
| `REDIS_PORT` | ❌ | `6379` | Redis 端口 |
| `REDIS_PASSWORD` | ❌ | — | Redis 密码 |

### 19.2 考纲配置规范

新增一个考纲的完整步骤：

1. **编辑 `backend/data/syllabi.json`**，添加考纲条目（参考第 5.2 节 schema）
2. **创建题库文件** `backend/data/{question_bank}.json`，初始为 `[]`
3. **运行生成脚本** `python scripts/seed_all_banks.py {id}` 生成初始题目
4. **前端无需改动** — 考纲列表、详情、做题页均从 `syllabi.json` 动态渲染

### 19.3 题目 JSON Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["id", "category", "sub_category", "question_type", "difficulty", "content", "answer"],
  "properties": {
    "id": { "type": "string", "description": "UUID 唯一标识" },
    "category": { "type": "string", "description": "对应 syllabi.json dimensions[].category" },
    "sub_category": { "type": "string", "description": "知识点子分类" },
    "kp_id": { "type": "string", "description": "知识点唯一标识" },
    "kp_name": { "type": "string", "description": "知识点显示名" },
    "question_type": {
      "type": "string",
      "enum": ["choice", "choice_single", "choice_multi", "choice_indefinite",
               "fill", "cloze", "translation", "essay", "short_answer",
               "calculation", "programming", "case_analysis", "teaching_design", "analysis"]
    },
    "difficulty": { "type": "integer", "minimum": 1, "maximum": 8 },
    "content": {
      "type": "object",
      "properties": {
        "stem": { "type": "string" },
        "options": { "type": "array", "items": { "type": "string" }},
        "input_description": { "type": "string" },
        "output_description": { "type": "string" },
        "constraints": { "type": "string" },
        "test_cases": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "input": { "type": "string" },
              "output": { "type": "string" },
              "description": { "type": "string" },
              "points": { "type": "integer", "default": 25 },
              "timeout_ms": { "type": "integer", "default": 5000 }
            }
          }
        }
      }
    },
    "answer": {},
    "explanation": { "type": "string" },
    "distractor_analysis": { "type": "object" }
  }
}
```

### 19.4 术语表

| 术语 | 英文 | 说明 |
|------|------|------|
| 考纲 | Syllabus | 一个标准化考试的定义，包含维度、题型、分数线、题库等 |
| 学科计划 | Subject Plan | 挂在考纲下的用户备考计划 |
| 诊断摸底 | Diagnosis | 用户首次做题评估，用于 AI 生成个性化计划 |
| 知识点掌握度 | KP Mastery | 对某个知识点（kp_name）的 EWMA 聚合分数 (0-100) |
| 题目状态 | Question State | 薄弱(weak <40%) / 待巩固(consolidating 40-60%) / 优势(strong ≥60%) |
| 每日任务 | Daily Task | 按计划天数分配的当天学习任务（含自动抽取题目） |
| 错题本 | Mistake Book | 按 plan/跨 plan 收集的答错题目列表 |
| AI 批改 | AI Judge | DeepSeek 对主观题（翻译/作文等）打分+反馈 |
| 代码判题 | Code Judge | 本地沙箱执行编程题 + 测试点评分 (AC/WA/TLE/RE) |
| EWMA | Exponentially Weighted Moving Average | 掌握度算法：`0.7×旧 + 0.3×新` |

---

> **文档结束** · 基智多智能体学习平台 (Jizhi Learn) · v2.2 · 2026-09-29