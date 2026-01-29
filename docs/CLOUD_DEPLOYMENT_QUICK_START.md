# 云端数据库部署 - 快速开始

## 🚀 5分钟快速部署

### 前提条件
- ✅ 已有阿里云账号（已实名认证）
- ✅ Mac 上已安装 PostgreSQL 客户端
- ✅ 本地数据库已有数据

---

## 步骤1: 创建阿里云 RDS 实例（5分钟）

1. **登录阿里云控制台**
   - 访问: https://ecs.console.aliyun.com/
   - 搜索"RDS" → 进入"云数据库 RDS"

2. **创建实例**
   - 点击"创建实例"
   - 选择配置：
     - **数据库类型**: PostgreSQL
     - **版本**: PostgreSQL 12
     - **系列**: 基础版（测试用）
     - **规格**: `pg.n2.medium.1` (1核2GB)
     - **存储**: 20GB
   - **设置密码**: 记录好密码（后续需要）
   - 点击"立即购买"

3. **等待创建完成**（约 5-10 分钟）

---

## 步骤2: 配置白名单（2分钟）

1. **进入实例详情**
   - 点击创建的 RDS 实例
   - 进入"数据安全性" → "白名单设置"

2. **添加 IP**
   - 点击"添加白名单分组"
   - 输入你的公网 IP（访问 https://www.ip138.com/ 查询）
   - 或输入 `0.0.0.0/0`（允许所有 IP，仅测试用）

---

## 步骤3: 获取连接信息（1分钟）

1. **查看连接地址**
   - 在实例详情页，点击"数据库连接"
   - 记录：
     - **连接地址**: 例如 `rm-xxxxx.pg.rds.aliyuncs.com`
     - **端口**: `3432`（默认）
     - **数据库名**: `postgres`（默认）

---

## 步骤4: 迁移数据（5分钟）

### 方法1: 使用迁移脚本（推荐）

1. **编辑迁移脚本**
   ```bash
   # 编辑 migrate_to_cloud.sh
   # 修改以下变量：
   CLOUD_HOST="你的RDS连接地址"
   CLOUD_PORT="3432"
   ```

2. **运行脚本**
   ```bash
   ./migrate_to_cloud.sh
   # 按提示输入密码
   ```

### 方法2: 手动迁移

```bash
# 1. 导出本地数据库
pg_dump -U postgres -d truck_parts_quotation -f backup.sql

# 2. 在云端创建数据库
psql -h 你的RDS地址 -p 3432 -U postgres -d postgres -c "CREATE DATABASE truck_parts_quotation;"

# 3. 导入数据
psql -h 你的RDS地址 -p 3432 -U postgres -d truck_parts_quotation -f backup.sql
```

---

## 步骤5: 更新应用配置（1分钟）

编辑 `config/settings.json`:

```json
{
  "database": {
    "host": "你的RDS连接地址",
    "port": 3432,
    "database": "truck_parts_quotation",
    "user": "postgres",
    "password": "你的RDS密码",
    "pool_size": 10,
    "max_overflow": 20,
    "pool_timeout": 30,
    "pool_recycle": 3600
  }
}
```

---

## 步骤6: 测试连接（1分钟）

```bash
# 重启应用
./start.sh

# 检查：
# 1. 状态栏数据库连接指示灯（应该是绿色）
# 2. 尝试查询数据
# 3. 检查 logs/app.log 是否有错误
```

---

## ✅ 完成！

现在你的应用已经连接到云端数据库了！

---

## 🔧 故障排除

### 连接失败？

1. **检查白名单**
   - 确认你的 IP 已添加到白名单
   - 查询当前 IP: https://www.ip138.com/

2. **检查密码**
   - 确认密码正确
   - 可以在阿里云控制台重置密码

3. **检查端口**
   - 阿里云默认端口是 `3432`，不是 `5432`

### 迁移失败？

1. **检查网络**
   - 确保网络连接稳定
   - 可以尝试使用压缩格式：
     ```bash
     pg_dump -U postgres -d truck_parts_quotation -F c -f backup.dump
     pg_restore -h 云端地址 -p 3432 -U postgres -d truck_parts_quotation backup.dump
     ```

2. **分批迁移**
   - 如果数据量很大，可以分批迁移
   - 先迁移表结构，再迁移数据

---

## 📚 详细文档

完整部署指南请查看: `docs/CLOUD_DATABASE_DEPLOYMENT.md`
