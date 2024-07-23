from pybit.unified_trading import HTTP
import datetime


def load_till_now(start, interval):
    session = HTTP(testnet=False)

    csv = open("data.csv", "w")
    csv.write("time,open,high,low,close,volume,turnover\n")

    while True:
        print(
            "Загрузка 1000 записей с интервалом "
            + str(interval)
            + " от "
            + datetime.datetime.fromtimestamp(start / 1000).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        )
        data = session.get_kline(
            symbol="BTCUSDT", interval=interval, start=start, limit=1000
        )

        if (
            data["retCode"] == 0
            and data["retMsg"] == "OK"
            and len(data["result"]["list"]) != 0
        ):
            for tick in data["result"]["list"]:
                tick = ",".join(tick) + "\n"
                csv.write(tick)
                # csv.flush()

            start = int(data["result"]["list"][0][0]) + interval * 60 * 1000
        else:
            break

    csv.close()


load_till_now(1546052400000, 15)
