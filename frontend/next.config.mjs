/** @type {import('next').NextConfig} */

const nextConfig = {
    output: "export",
    //構建完之後不要留給那台常駐的start server，直接把每一頁都渲染成靜態的html。連同資源一起塞進一個out的文件夾裡邊
};

export default nextConfig;