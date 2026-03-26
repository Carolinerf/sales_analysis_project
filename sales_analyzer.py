import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
import os
import json
import base64
from typing import Optional

matplotlib.use("Agg")
plt.rcParams["font.sans-serif"] = ["STHeiti", "PingFang SC", "Hiragino Sans"]
plt.rcParams["axes.unicode_minus"] = False


class SaleDataAnalyzer:
    def __init__(self, file_path: str, output_dir: str = "reports") -> None:
        self.file_path: str = file_path
        self.output_dir: str = output_dir
        self.df: Optional[pd.DataFrame] = None
        self.setup_environment()

    def setup_environment(self) -> None:
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def load_data(self) -> bool:
        try:
            self.df = pd.read_csv(self.file_path)
            if "Date" in self.df.columns:
                self.df["Date"] = pd.to_datetime(self.df["Date"])
            return True
        except Exception:
            return False

    def get_stats(self) -> dict:
        if self.df is None:
            return {}
        return {
            "total_sales": float(self.df["Sales"].sum()),
            "order_count": len(self.df),
            "avg_sales": float(self.df["Sales"].mean()),
        }

    def get_monthly_sales(self) -> list[dict]:
        if self.df is None:
            return []
        self.df["Month"] = self.df["Date"].dt.to_period("M")
        monthly = self.df.groupby("Month")["Sales"].sum().reset_index()
        return [
            {"month": str(row["Month"]), "sales": float(row["Sales"])}
            for _, row in monthly.iterrows()
        ]

    def get_category_sales(self) -> list[dict]:
        if self.df is None:
            return []
        category = (
            self.df.groupby("Category")["Sales"].sum().sort_values(ascending=False)
        )
        return [
            {"name": str(name), "sales": float(value)}
            for name, value in category.items()
        ]

    def get_city_sales(self) -> list[dict]:
        if self.df is None:
            return []
        city = self.df.groupby("City")["Sales"].sum().sort_values(ascending=False)
        return [
            {"name": str(name), "sales": float(value)} for name, value in city.items()
        ]

    def get_product_summary(self) -> list[dict]:
        if self.df is None:
            return []
        product = (
            self.df.groupby("Product")
            .agg(average_price=("Price", "mean"), total_quantity=("Quantity", "sum"))
            .reset_index()
        )
        return [
            {
                "name": str(row["Product"]),
                "price": float(row["average_price"]),
                "quantity": int(row["total_quantity"]),
            }
            for _, row in product.iterrows()
        ]

    def save_charts(self) -> None:
        if self.df is None:
            return

        self.df["Month"] = self.df["Date"].dt.to_period("M")
        monthly_sales = self.df.groupby("Month")["Sales"].sum()
        plt.figure(figsize=(12, 6))
        plt.plot(
            [str(m) for m in monthly_sales.index],
            monthly_sales.values,
            marker="o",
            color="#4A90D9",
        )
        plt.title("Monthly Sales Trend", fontsize=14, fontweight="bold")
        plt.xlabel("Month")
        plt.ylabel("Sales (CNY)")
        plt.grid(True, linestyle="--", alpha=0.6)
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, "monthly_sales_trend.png"), dpi=150)
        plt.close()

        category_sales = (
            self.df.groupby("Category")["Sales"].sum().sort_values(ascending=False)
        )
        city_sales = self.df.groupby("City")["Sales"].sum().sort_values(ascending=False)
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        axes[0].bar(
            category_sales.index,
            category_sales.values,
            color=["#4A90D9", "#5AC8A0", "#F5A623"],
        )
        axes[0].set_title("Sales by Category", fontsize=12, fontweight="bold")
        axes[0].set_ylabel("Sales (CNY)")
        axes[0].tick_params(axis="x", rotation=45)

        axes[1].bar(
            city_sales.index,
            city_sales.values,
            color=["#7ED321", "#D0021B", "#9B59B6", "#F8E71C", "#50E3C2"],
        )
        axes[1].set_title("Sales by City", fontsize=12, fontweight="bold")
        axes[1].set_ylabel("Sales (CNY)")
        axes[1].tick_params(axis="x", rotation=45)

        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, "category_city_sales.png"), dpi=150)
        plt.close()

        product_summary = (
            self.df.groupby("Product")
            .agg(average_price=("Price", "mean"), total_quantity=("Quantity", "sum"))
            .reset_index()
        )
        plt.figure(figsize=(10, 6))
        plt.scatter(
            product_summary["average_price"],
            product_summary["total_quantity"],
            s=product_summary["total_quantity"] / 8,
            alpha=0.7,
            c=product_summary["average_price"],
            cmap="coolwarm",
        )
        for _, row in product_summary.iterrows():
            plt.annotate(
                row["Product"],
                (row["average_price"], row["total_quantity"]),
                fontsize=9,
            )
        plt.title("Price vs Quantity by Product", fontsize=14, fontweight="bold")
        plt.xlabel("Average Price (CNY)")
        plt.ylabel("Total Quantity")
        plt.grid(True, linestyle=":", alpha=0.5)
        plt.tight_layout()
        plt.savefig(
            os.path.join(self.output_dir, "price_quantity_scatter.png"), dpi=150
        )
        plt.close()

    def generate_dashboard_data(self) -> dict:
        return {
            "stats": self.get_stats(),
            "monthly": self.get_monthly_sales(),
            "category": self.get_category_sales(),
            "city": self.get_city_sales(),
            "product": self.get_product_summary(),
        }

    def run(self) -> None:
        if self.load_data():
            self.save_charts()
            print("Charts generated successfully!")


def image_to_base64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def generate_html(data: dict, output_path: str = "dashboard.html") -> None:
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>销售数据分析看板</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ 
            font-family: "PingFang SC", "STHeiti", -apple-system, sans-serif; 
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh; padding: 20px;
        }}
        .container {{ max-width: 1400px; margin: 0 auto; }}
        
        header {{
            text-align: center; padding: 30px 0;
            background: rgba(255,255,255,0.05); border-radius: 20px;
            margin-bottom: 30px; backdrop-filter: blur(10px);
        }}
        header h1 {{
            color: #fff; font-size: 2.5rem; margin-bottom: 10px;
            text-shadow: 0 2px 10px rgba(0,0,0,0.3);
        }}
        header p {{ color: #8892b0; font-size: 1rem; }}
        
        .stats-grid {{
            display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px; margin-bottom: 30px;
        }}
        .stat-card {{
            background: rgba(255,255,255,0.08); border-radius: 16px; padding: 25px;
            backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.1);
            transition: transform 0.3s, box-shadow 0.3s;
        }}
        .stat-card:hover {{ transform: translateY(-5px); box-shadow: 0 10px 30px rgba(0,0,0,0.3); }}
        .stat-icon {{ font-size: 2rem; margin-bottom: 10px; }}
        .stat-value {{ 
            color: #64ffda; font-size: 2rem; font-weight: bold; 
            text-shadow: 0 2px 10px rgba(100,255,218,0.3);
        }}
        .stat-label {{ color: #8892b0; font-size: 0.9rem; margin-top: 5px; }}
        
        .chart-section {{
            background: rgba(255,255,255,0.05); border-radius: 20px; padding: 25px;
            margin-bottom: 20px; border: 1px solid rgba(255,255,255,0.1);
        }}
        .chart-section h2 {{
            color: #fff; font-size: 1.3rem; margin-bottom: 20px; padding-bottom: 10px;
            border-bottom: 2px solid #64ffda; display: inline-block;
        }}
        
        .charts-grid-2 {{
            display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 20px;
        }}
        
        canvas {{ max-height: 350px; }}
        
        .table-container {{
            overflow-x: auto; margin-top: 15px;
        }}
        table {{
            width: 100%; border-collapse: collapse; background: rgba(255,255,255,0.05);
            border-radius: 10px; overflow: hidden;
        }}
        th, td {{ padding: 12px 15px; text-align: left; }}
        th {{ background: rgba(100,255,218,0.2); color: #fff; font-weight: 600; }}
        td {{ color: #ccd6f6; border-bottom: 1px solid rgba(255,255,255,0.1); }}
        tr:hover td {{ background: rgba(255,255,255,0.1); }}
        
        .footer {{
            text-align: center; padding: 30px; color: #8892b0; font-size: 0.85rem;
        }}
        
        @media (max-width: 768px) {{
            .charts-grid-2 {{ grid-template-columns: 1fr; }}
            header h1 {{ font-size: 1.8rem; }}
            .stat-value {{ font-size: 1.5rem; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>📊 销售数据分析看板</h1>
            <p>Sales Data Analytics Dashboard</p>
        </header>
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-icon">💰</div>
                <div class="stat-value">¥{data["stats"]["total_sales"]:,.0f}</div>
                <div class="stat-label">总销售额</div>
            </div>
            <div class="stat-card">
                <div class="stat-icon">📦</div>
                <div class="stat-value">{data["stats"]["order_count"]:,}</div>
                <div class="stat-label">订单总数</div>
            </div>
            <div class="stat-card">
                <div class="stat-icon">📈</div>
                <div class="stat-value">¥{data["stats"]["avg_sales"]:,.0f}</div>
                <div class="stat-label">平均订单金额</div>
            </div>
            <div class="stat-card">
                <div class="stat-icon">🏪</div>
                <div class="stat-value">{len(data["category"])}</div>
                <div class="stat-label">产品类别</div>
            </div>
        </div>
        
        <div class="chart-section">
            <h2>📅 月度销售趋势</h2>
            <canvas id="monthlyChart"></canvas>
        </div>
        
        <div class="charts-grid-2">
            <div class="chart-section">
                <h2>📦 产品类别销售</h2>
                <canvas id="categoryChart"></canvas>
            </div>
            <div class="chart-section">
                <h2>🏙️ 城市销售分布</h2>
                <canvas id="cityChart"></canvas>
            </div>
        </div>
        
        <div class="chart-section">
            <h2>💰 产品价格与销量关系</h2>
            <canvas id="productChart"></canvas>
        </div>
        
        <div class="chart-section">
            <h2>📋 产品明细表</h2>
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>产品名称</th>
                            <th>平均价格 (¥)</th>
                            <th>总销量</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join(f"<tr><td>{p['name']}</td><td>¥{p['price']:,.2f}</td><td>{p['quantity']:,}</td></tr>" for p in data["product"])}
                    </tbody>
                </table>
            </div>
        </div>
        
        <div class="footer">
            <p>Powered by Python • Pandas • Matplotlib • Chart.js</p>
        </div>
    </div>
    
    <script>
        const monthlyData = {json.dumps(data["monthly"], ensure_ascii=False)};
        const categoryData = {json.dumps(data["category"], ensure_ascii=False)};
        const cityData = {json.dumps(data["city"], ensure_ascii=False)};
        const productData = {json.dumps(data["product"], ensure_ascii=False)};
        
        new Chart(document.getElementById("monthlyChart"), {{
            type: "line",
            data: {{
                labels: monthlyData.map(d => d.month),
                datasets: [{{
                    label: "销售额",
                    data: monthlyData.map(d => d.sales),
                    borderColor: "#64ffda",
                    backgroundColor: "rgba(100, 255, 218, 0.1)",
                    fill: true,
                    tension: 0.4,
                    pointBackgroundColor: "#64ffda",
                    pointRadius: 4
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    x: {{ grid: {{ color: "rgba(255,255,255,0.1)" }}, ticks: {{ color: "#8892b0" }} }},
                    y: {{ grid: {{ color: "rgba(255,255,255,0.1)" }}, ticks: {{ color: "#8892b0", callback: v => "¥" + (v/1000).toFixed(0) + "k" }} }}
                }}
            }}
        }});
        
        new Chart(document.getElementById("categoryChart"), {{
            type: "bar",
            data: {{
                labels: categoryData.map(d => d.name),
                datasets: [{{
                    label: "销售额",
                    data: categoryData.map(d => d.sales),
                    backgroundColor: ["#64ffda", "#4A90D9", "#F5A623"]
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    x: {{ grid: {{ display: false }}, ticks: {{ color: "#8892b0" }} }},
                    y: {{ grid: {{ color: "rgba(255,255,255,0.1)" }}, ticks: {{ color: "#8892b0" }} }}
                }}
            }}
        }});
        
        new Chart(document.getElementById("cityChart"), {{
            type: "bar",
            data: {{
                labels: cityData.map(d => d.name),
                datasets: [{{
                    label: "销售额",
                    data: cityData.map(d => d.sales),
                    backgroundColor: ["#7ED321", "#D0021B", "#9B59B6", "#F8E71C", "#50E3C2"]
                }}]
            }},
            options: {{
                indexAxis: "y",
                responsive: true,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    x: {{ grid: {{ color: "rgba(255,255,255,0.1)" }}, ticks: {{ color: "#8892b0" }} }},
                    y: {{ grid: {{ display: false }}, ticks: {{ color: "#8892b0" }} }}
                }}
            }}
        }});
        
        new Chart(document.getElementById("productChart"), {{
            type: "scatter",
            data: {{
                datasets: [{{
                    label: "产品",
                    data: productData.map(d => ({{ x: d.price, y: d.quantity }})),
                    backgroundColor: productData.map(d => {{
                        const ratio = d.price / Math.max(...productData.map(p => p.price));
                        return ratio > 0.7 ? "#ff6b6b" : ratio > 0.4 ? "#feca57" : "#48dbfb";
                    }}),
                    pointRadius: productData.map(d => Math.max(8, d.quantity / 50))
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{ display: false }},
                    tooltip: {{
                        callbacks: {{
                            label: (ctx) => {{
                                const p = productData[ctx.dataIndex];
                                return `${{p.name}}: ¥${{p.price.toFixed(0)}}, 销量: ${{p.quantity}}`;
                            }}
                        }}
                    }}
                }},
                scales: {{
                    x: {{ 
                        title: {{ display: true, text: "平均价格 (¥)", color: "#8892b0" }},
                        grid: {{ color: "rgba(255,255,255,0.1)" }}, 
                        ticks: {{ color: "#8892b0" }} 
                    }},
                    y: {{ 
                        title: {{ display: true, text: "总销量", color: "#8892b0" }},
                        grid: {{ color: "rgba(255,255,255,0.1)" }}, 
                        ticks: {{ color: "#8892b0" }} 
                    }}
                }}
            }}
        }});
    </script>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Dashboard generated: {output_path}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Sales Data Analyzer")
    parser.add_argument(
        "--mode",
        choices=["cli", "web"],
        default="web",
        help="运行模式: cli生成图表, web生成看板",
    )
    parser.add_argument("--data", default="sales_data.csv", help="数据文件路径")
    parser.add_argument("--output", default="reports", help="输出目录")
    args = parser.parse_args()

    analyzer = SaleDataAnalyzer(file_path=args.data, output_dir=args.output)

    if args.mode == "cli":
        analyzer.run()
    else:
        analyzer.load_data()
        data = analyzer.generate_dashboard_data()
        generate_html(data, "dashboard.html")
