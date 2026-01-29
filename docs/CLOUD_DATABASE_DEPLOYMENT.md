# 云端数据库部署指南

## 一、云端数据库服务商选择

### 推荐方案对比

| 服务商 | 服务名称 | 优点 | 缺点 | 适用场景 |
|--------|---------|------|------|----------|
| **阿里云** | RDS PostgreSQL | 国内访问快、中文支持好 | 需要实名认证 | 国内用户、企业 |
| **腾讯云** | TencentDB for PostgreSQL | 国内访问快、价格适中 | 需要实名认证 | 国内用户、企业 |
| **AWS** | RDS PostgreSQL | 全球覆盖、功能强大 | 国内访问可能较慢 | 国际业务 |
| **Azure** | Azure Database for PostgreSQL | 与微软生态集成好 | 国内访问可能较慢 | 使用 Azure 服务 |
| **华为云** | RDS PostgreSQL | 国内访问快 | 生态相对较小 | 国内用户 |

### 推荐：阿里云 RDS PostgreSQL（国内用户）

---

## 二、阿里云 RDS PostgreSQL 部署

### 步骤1: 创建 RDS 实例

1. **登录阿里云控制台**
   - 访问: https://ecs.console.aliyun.com/
   - 登录账号（需要实名认证）

2. **创建 RDS 实例**
   - 进入"云数据库 RDS" → "PostgreSQL"
   - 点击"创建实例"
   - 选择配置：
     - **地域**: 选择离你最近的地域（如：华东1-杭州）
     - **数据库类型**: PostgreSQL
     - **版本**: PostgreSQL 12 或更高
     - **系列**: 基础版（测试）或高可用版（生产）
     - **存储类型**: SSD云盘
     - **实例规格**: 
       - 测试环境: `pg.n2.medium.1` (1核2GB)
       - 生产环境: `pg.n2.large.1` (2核4GB) 或更高
     - **存储空间**: 20GB 起（根据数据量调整）
     - **网络类型**: 专有网络 VPC
     - **可用区**: 默认

3. **设置账号密码**
   - **数据库账号**: `postgres`（默认）或自定义
   - **密码**: 设置强密码（建议包含大小写字母、数字、特殊字符）
   - **确认密码**: 再次输入密码

4. **完成创建**
   - 点击"立即购买"或"创建实例"
   - 等待 5-10 分钟，实例创建完成

### 步骤2: 配置白名单

1. **添加 IP 白名单**
   - 进入 RDS 实例详情页
   - 点击"数据安全性" → "白名单设置"
   - 点击"添加白名单分组"
   - 添加你的 IP 地址：
     - **本地 Mac**: 查询你的公网 IP（访问 https://www.ip138.com/）
     - **服务器**: 添加服务器的公网 IP
     - **允许所有 IP**: `0.0.0.0/0`（不推荐，仅测试用）

2. **保存白名单**
   - 点击"确定"保存

### 步骤3: 获取连接信息

1. **查看连接地址**
   - 进入 RDS 实例详情页
   - 点击"数据库连接"
   - 记录以下信息：
     - **连接地址**: 例如 `rm-xxxxx.pg.rds.aliyuncs.com`
     - **端口**: `3432`（默认）或自定义端口
     - **数据库名**: `postgres`（默认）
     - **账号**: `postgres`
     - **密码**: 你设置的密码

### 步骤4: 测试连接

在 Mac 上测试连接：

```bash
# 安装 PostgreSQL 客户端（如果未安装）
brew install postgresql@14

# 测试连接
psql -h rm-xxxxx.pg.rds.aliyuncs.com -p 3432 -U postgres -d postgres

# 输入密码后，如果看到 postgres=> 提示符，说明连接成功
```

---

## 三、从本地数据库迁移到云端

### 方法1: 使用 pg_dump 和 psql（推荐）

#### 步骤1: 导出本地数据库

在 Mac 上执行：

```bash
# 导出数据库结构和数据
pg_dump -U postgres -d truck_parts_quotation -F c -f truck_parts_quotation.dump

# 或导出为 SQL 文件
pg_dump -U postgres -d truck_parts_quotation -f truck_parts_quotation.sql
```

#### 步骤2: 在云端创建数据库

```bash
# 连接到云端数据库
psql -h rm-xxxxx.pg.rds.aliyuncs.com -p 3432 -U postgres -d postgres

# 在 psql 中执行
CREATE DATABASE truck_parts_quotation;
\q
```

#### 步骤3: 导入数据到云端

```bash
# 方法1: 使用 dump 文件（推荐，更快）
pg_restore -h rm-xxxxx.pg.rds.aliyuncs.com -p 3432 -U postgres -d truck_parts_quotation -v truck_parts_quotation.dump

# 方法2: 使用 SQL 文件
psql -h rm-xxxxx.pg.rds.aliyuncs.com -p 3432 -U postgres -d truck_parts_quotation -f truck_parts_quotation.sql
```

#### 步骤4: 验证数据

```bash
# 连接到云端数据库
psql -h rm-xxxxx.pg.rds.aliyuncs.com -p 3432 -U postgres -d truck_parts_quotation

# 查看表
\dt

# 查看数据量
SELECT COUNT(*) FROM parts;
SELECT COUNT(*) FROM supplier_prices;

# 退出
\q
```

### 方法2: 使用阿里云 DTS（数据迁移服务）

如果数据量很大（GB 级别），可以使用阿里云 DTS：

1. **创建迁移任务**
   - 进入"数据传输服务 DTS"
   - 创建"数据迁移"任务
   - 配置源数据库（本地）和目标数据库（云端）

2. **执行迁移**
   - 启动迁移任务
   - 等待迁移完成

---

## 四、修改应用配置

### 步骤1: 更新配置文件

编辑 `config/settings.json`：

```json
{
  "database": {
    "host": "rm-xxxxx.pg.rds.aliyuncs.com",
    "port": 3432,
    "database": "truck_parts_quotation",
    "user": "postgres",
    "password": "你的云端数据库密码",
    "pool_size": 10,
    "max_overflow": 20,
    "pool_timeout": 30,
    "pool_recycle": 3600
  },
  "logging": {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": "logs/app.log",
    "max_bytes": 10485760,
    "backup_count": 5
  },
  "app": {
    "name": "卡车零件报价管理系统",
    "version": "1.0.0"
  }
}
```

### 步骤2: 测试应用连接

1. **重启应用**
   ```bash
   ./start.sh
   ```

2. **检查连接状态**
   - 查看状态栏的数据库连接指示灯
   - 应该显示绿色（连接成功）

3. **测试功能**
   - 尝试查询数据
   - 尝试导入数据
   - 检查日志文件是否有错误

---

## 五、其他云服务商部署

### 腾讯云 TencentDB for PostgreSQL

1. **创建实例**
   - 访问: https://console.cloud.tencent.com/cdb
   - 选择 PostgreSQL
   - 配置实例参数（类似阿里云）

2. **配置安全组**
   - 添加安全组规则
   - 允许 PostgreSQL 端口（默认 5432）

3. **获取连接信息**
   - 查看实例详情
   - 记录连接地址和端口

4. **迁移数据**
   - 使用相同的 pg_dump 和 pg_restore 方法

### AWS RDS PostgreSQL

1. **创建 RDS 实例**
   - 访问: https://console.aws.amazon.com/rds/
   - 选择 PostgreSQL
   - 配置实例参数

2. **配置安全组**
   - 添加入站规则
   - 允许 PostgreSQL 端口（默认 5432）
   - 源 IP 设置为你的 IP

3. **获取连接信息**
   - 查看实例端点（Endpoint）
   - 记录连接地址和端口

4. **迁移数据**
   - 使用相同的 pg_dump 和 pg_restore 方法

---

## 六、安全建议

### 1. 网络安全

- ✅ **使用白名单**: 只允许特定 IP 访问
- ✅ **使用 VPC**: 将数据库放在私有网络中
- ✅ **使用 SSL 连接**: 启用 SSL 加密（如果支持）

### 2. 账号安全

- ✅ **强密码**: 使用复杂密码
- ✅ **最小权限**: 创建专用数据库账号，只授予必要权限
- ✅ **定期更换密码**: 定期更新数据库密码

### 3. 数据安全

- ✅ **定期备份**: 启用自动备份
- ✅ **加密存储**: 启用数据加密
- ✅ **监控告警**: 设置异常访问告警

---

## 七、成本估算

### 阿里云 RDS PostgreSQL（参考价格）

| 规格 | 配置 | 月费用（约） | 适用场景 |
|------|------|------------|----------|
| 基础版 | 1核2GB, 20GB | ¥200-300 | 测试、小规模 |
| 高可用版 | 2核4GB, 50GB | ¥500-800 | 生产环境 |
| 高可用版 | 4核8GB, 100GB | ¥1000-1500 | 大规模生产 |

**注意**: 实际价格以阿里云官网为准，可能有优惠活动。

---

## 八、常见问题

### Q1: 连接超时

**原因**: 白名单未配置或 IP 地址错误

**解决**:
1. 检查白名单设置
2. 确认你的公网 IP 地址
3. 检查防火墙设置

### Q2: 连接被拒绝

**原因**: 端口错误或安全组未开放

**解决**:
1. 确认端口号（阿里云默认 3432，不是 5432）
2. 检查安全组规则
3. 确认网络类型（专有网络 VPC）

### Q3: 密码错误

**原因**: 密码输入错误或密码包含特殊字符

**解决**:
1. 确认密码正确
2. 如果密码包含特殊字符，可能需要转义
3. 在阿里云控制台重置密码

### Q4: 迁移数据失败

**原因**: 数据量太大或网络不稳定

**解决**:
1. 分批迁移数据
2. 使用压缩格式（-F c）
3. 使用阿里云 DTS 服务

---

## 九、迁移脚本

创建 `migrate_to_cloud.sh` 脚本：

```bash
#!/bin/bash
# 从本地数据库迁移到云端数据库

# 配置信息（请修改为你的实际信息）
LOCAL_DB="truck_parts_quotation"
LOCAL_USER="postgres"
CLOUD_HOST="rm-xxxxx.pg.rds.aliyuncs.com"
CLOUD_PORT="3432"
CLOUD_DB="truck_parts_quotation"
CLOUD_USER="postgres"

echo "========================================"
echo "数据库迁移脚本：本地 → 云端"
echo "========================================"
echo

# 步骤1: 导出本地数据库
echo "[1/3] 导出本地数据库..."
pg_dump -U $LOCAL_USER -d $LOCAL_DB -F c -f truck_parts_quotation.dump
if [ $? -eq 0 ]; then
    echo "✓ 导出成功"
else
    echo "✗ 导出失败"
    exit 1
fi

# 步骤2: 在云端创建数据库（如果不存在）
echo "[2/3] 检查云端数据库..."
psql -h $CLOUD_HOST -p $CLOUD_PORT -U $CLOUD_USER -d postgres -c "SELECT 1 FROM pg_database WHERE datname='$CLOUD_DB';" -t | grep -q 1
if [ $? -ne 0 ]; then
    echo "创建云端数据库..."
    psql -h $CLOUD_HOST -p $CLOUD_PORT -U $CLOUD_USER -d postgres -c "CREATE DATABASE $CLOUD_DB;"
    if [ $? -eq 0 ]; then
        echo "✓ 数据库创建成功"
    else
        echo "✗ 数据库创建失败"
        exit 1
    fi
else
    echo "✓ 数据库已存在"
fi

# 步骤3: 导入数据到云端
echo "[3/3] 导入数据到云端..."
pg_restore -h $CLOUD_HOST -p $CLOUD_PORT -U $CLOUD_USER -d $CLOUD_DB -v truck_parts_quotation.dump
if [ $? -eq 0 ]; then
    echo "✓ 导入成功"
else
    echo "✗ 导入失败"
    exit 1
fi

echo
echo "========================================"
echo "迁移完成！"
echo "========================================"
echo
echo "请更新 config/settings.json 中的数据库连接信息"
```

---

## 十、快速开始

### 最简步骤

1. **创建阿里云 RDS 实例**（5-10分钟）
2. **配置白名单**（添加你的 IP）
3. **导出本地数据**:
   ```bash
   pg_dump -U postgres -d truck_parts_quotation -f backup.sql
   ```
4. **导入到云端**:
   ```bash
   psql -h 云端地址 -p 3432 -U postgres -d truck_parts_quotation -f backup.sql
   ```
5. **更新配置文件** `config/settings.json`
6. **重启应用测试**

---

**需要帮助？查看详细步骤或联系技术支持！**
