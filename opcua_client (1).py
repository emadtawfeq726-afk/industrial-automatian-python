import asyncio
from asyncua import Client
from asyncua.common.node import Node
from datetime import datetime

# ─── الإعدادات ───────────────────────────────────────────
PLC_URL       = 'opc.tcp://192.168.0.3:4840'
READ_INTERVAL = 2.0  # ثانيتين بين كل قراءة

# Node IDs — تأكد أنها مطابقة للـ UaExpert
TAG_TEMPERATURE  = 'ns=3;s="OPC_UA_Data"."Temperature"'
TAG_PRESSURE     = 'ns=3;s="OPC_UA_Data"."Pressure"'
TAG_MOTOR_SPEED  = 'ns=3;s="OPC_UA_Data"."Motor_speed"'
TAG_MOTOR_RUN    = 'ns=3;s="OPC_UA_Data"."Motor_Run"'

# ─── Read Function ────────────────────────────────────────
async def read_all_tags(client: Client):
    '''قراءة كل الـ Tags من الـ PLC'''
    node_temp   = client.get_node(TAG_TEMPERATURE)
    node_press  = client.get_node(TAG_PRESSURE)
    node_speed  = client.get_node(TAG_MOTOR_SPEED)
    node_run    = client.get_node(TAG_MOTOR_RUN)

    temp   = await node_temp.read_value()
    press  = await node_press.read_value()
    speed  = await node_speed.read_value()
    run    = await node_run.read_value()

    return {
        'Temperature':  round(float(temp),  2),
        'Pressure':     round(float(press), 2),
        'Motor_Speed':  int(speed),
        'Motor_Run':    bool(run),
    }

# ─── Subscription Handler ─────────────────────────────────
class DataChangeHandler:
    '''Handler للـ Subscription — بيتنادى عند تغيير أي قيمة'''
    async def datachange_notification(self, node: Node, val, data):
        node_name = (await node.read_browse_name()).Name
        timestamp = datetime.now().strftime('%H:%M:%S')
        print(f'[{timestamp}] 🔔 CHANGE: {node_name} = {val}')

# ─── Main ─────────────────────────────────────────────────
async def main():
    print(f'🔌 Connecting to PLC at {PLC_URL}...')

    async with Client(url=PLC_URL) as client:
        print(f'✅ Connected! Server: {client.server_url}')

        # ─── اكتشاف الـ Namespace Index ───
        # تم تصحيح المسافات هنا (يجب أن تكون محاذية لـ print أعلاها)
        try:
            uri = 'urn:Siemens.com:SimaticS7PlcOpcUaServer'
            idx = await client.get_namespace_index(uri)
            print(f'📋 Siemens Namespace Index: {idx}')
        except ValueError:
            print('⚠️ Namespace URI not found, using default IDs.')

        # ─── إعداد Subscription للتغييرات التلقائية ───
        handler      = DataChangeHandler()
        subscription = await client.create_subscription(2000, handler)

        # اشترك في الـ Tags المهمة
        nodes_to_watch = [
            client.get_node(TAG_TEMPERATURE),
            client.get_node(TAG_MOTOR_RUN),
        ]
        await subscription.subscribe_data_change(nodes_to_watch)
        print('👁️  Subscribed to Temperature and Motor_Run')

        # ─── Loop القراءة الدورية ───
        print(f'\n📡 Reading every {READ_INTERVAL}s — Press Ctrl+C to stop\n')
        print(f'{"─"*55}')

        try:
            while True:
                data = await read_all_tags(client)
                ts   = datetime.now().strftime('%H:%M:%S')
                print(f'[{ts}]  🌡️  Temp={data["Temperature"]}°C  |'
                      f'  💨 Press={data["Pressure"]}bar  |'
                      f'  ⚙️  Speed={data["Motor_Speed"]}rpm  |'
                      f'  🔆 Run={data["Motor_Run"]}')
                await asyncio.sleep(READ_INTERVAL)
        except asyncio.CancelledError:
            pass
        except KeyboardInterrupt:
            print('\n🛑 Stopped by user')
        finally:
            await subscription.delete()
            print('✅ Subscription deleted. Goodbye!')

# ─── Entry Point ──────────────────────────────────────────
if __name__ == '__main__':
    asyncio.run(main())