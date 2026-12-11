# 受控文件读取参考工具

`guarded_reader.py` 是一个最小 Python 参考实现，用于演示如何在读取文件之前执行身份和路径授权检查。

## 它做什么

- 根据可信身份标识查找角色。
- 默认拒绝未知身份。
- 只允许读取明确授权的相对路径。
- 拒绝路径穿越和工作区外路径。
- 读取前先完成授权判断。

## 本地测试

从仓库根目录运行：

```bash
python tools/file-access/guarded_reader.py \
  --policy permissions/policy.example.json \
  --actor advisor-a \
  --path knowledge/students/advisor-a/student-001.md
```

注意：示例 CLI 中的 `--actor` 仅用于本地演示，不可直接暴露给 Agent 或终端用户作为身份选择参数。真实集成必须由可信飞书适配层传入已验证身份。

测试拒绝访问：

```bash
python tools/file-access/guarded_reader.py \
  --policy permissions/policy.example.json \
  --actor advisor-a \
  --path knowledge/students/restricted/student-002.md
```

预期返回权限拒绝。

## OpenClaw 集成边界

这个脚本不是完整的 OpenClaw 插件，也不会自动从飞书事件中获取 Open ID。要用于实际演示，需要把读取逻辑包装为 OpenClaw 可调用的自定义工具，并由可信渠道适配层注入身份。

如果当前部署无法把可信发送者身份安全传给工具，就先不要把它作为真实权限演示；可以用本地测试展示授权逻辑，同时明确标注渠道身份接入尚未完成。
